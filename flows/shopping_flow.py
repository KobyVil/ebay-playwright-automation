from __future__ import annotations

import logging
import random
from pathlib import Path
from typing import List, Optional, Set, Type, TypeVar

import allure
from playwright.sync_api import BrowserContext, Page

from pages.base_page import BasePage
from pages.cart_page import CartPage
from pages.home_page import HomePage
from pages.item_page import ItemPage
from pages.login_page import LoginPage
from pages.search_results_page import SearchResultsPage
from utils.evidence import save_screenshot

log = logging.getLogger("ShoppingFlow")

P = TypeVar("P", bound=BasePage)


class ShoppingFlow:
    MAX_SKIPPED_ITEMS = 10

    def __init__(self, context: BrowserContext, page: Page, base_url: str,
                 artifacts_dir: Path, challenge_wait_ms: int = 45000, seed: Optional[int] = None):
        self.context = context
        self.page = page
        self.base_url = base_url
        self.artifacts_dir = artifacts_dir
        self.challenge_wait_ms = challenge_wait_ms
        self.rng = random.Random(seed)
        self._results: Optional[SearchResultsPage] = None
        self._max_price: Optional[float] = None
        self._tried: Set[str] = set()

    def _pom(self, cls: Type[P], page: Optional[Page] = None) -> P:
        return cls(page or self.page, self.base_url, self.challenge_wait_ms)

    @allure.step("login")
    def login(self, username: Optional[str], password: Optional[str]) -> bool:
        if not username or not password:
            log.info("no credentials, running as guest")
            return False
        login_page = self._pom(LoginPage)
        login_page.login(username, password)
        return login_page.is_logged_in()

    @allure.step("clear cart")
    def clear_cart(self) -> None:
        self._pom(CartPage).empty_cart()

    @allure.step("searchItemsByNameUnderPrice({query}, {max_price}, {limit})")
    def search_items_by_name_under_price(self, query: str, max_price: float, limit: int = 5) -> List[str]:
        self._pom(HomePage).open().search(query)
        results = self._pom(SearchResultsPage)
        results.apply_max_price(max_price)
        urls = results.collect_links_under(max_price, limit)
        self._results, self._max_price = results, max_price
        self._tried.update(urls)
        log.info("found %d/%d items: %s", len(urls), limit, urls)
        allure.attach("\n".join(urls) or "(none)", name="item urls", attachment_type=allure.attachment_type.TEXT)
        return urls

    @allure.step("addItemsToCart({urls})")
    def add_items_to_cart(self, urls: List[str], max_price: Optional[float] = None) -> List[str]:
        # skip items where price + shipping > max_price and take the next one instead
        max_price = self._max_price if max_price is None else max_price
        wanted = len(urls)
        queue = list(urls)
        self._tried.update(urls)
        added: List[str] = []
        skipped = 0
        while len(added) < wanted:
            if not queue:
                if skipped >= self.MAX_SKIPPED_ITEMS or self._results is None or max_price is None:
                    break
                queue = self._results.collect_links_under(max_price, wanted - len(added), exclude=self._tried)
                self._tried.update(queue)
                if not queue:
                    break
            url = queue.pop(0)
            if self._add_item_if_within_price(url, len(added) + 1, max_price):
                added.append(url)
            else:
                skipped += 1
        if len(added) < wanted:
            log.warning("added %d/%d items; %d skipped because price + shipping > %s",
                        len(added), wanted, skipped, max_price)
        self.page.bring_to_front()
        return added

    def _add_item_if_within_price(self, url: str, n: int, max_price: Optional[float]) -> bool:
        with allure.step(f"add item {n}: {url}"):
            tab = self.context.new_page()
            try:
                item = self._pom(ItemPage, tab)
                item.goto(url)
                variants = item.choose_random_variants(self.rng)
                title = item.title()
                if max_price is not None:
                    price, shipping = item.price(), item.shipping_cost()
                    total = None if price is None else round(price + shipping, 2)
                    allure.attach(f"price={price}\nshipping={shipping}\ntotal={total}\nmax_price={max_price}\n"
                                  f"shipping row: {item.shipping_text() or '(none)'}",
                                  name="price check", attachment_type=allure.attachment_type.TEXT)
                    if total is None or total > max_price:
                        log.info("skipping '%s': price=%s + shipping=%s = %s > max %s",
                                 title, price, shipping, total, max_price)
                        save_screenshot(tab, self.artifacts_dir, f"skipped_item_{url.rstrip('/').rsplit('/', 1)[-1]}")
                        return False
                    log.info("item %d '%s' price=%s + shipping=%s = %s <= max %s",
                             n, title, price, shipping, total, max_price)
                log.info("item %d '%s' variants=%s", n, title, variants)
                item.add_to_cart()
                save_screenshot(tab, self.artifacts_dir, f"added_item_{n}")
                return True
            finally:
                tab.close()

    @allure.step("assertCartTotalNotExceeds({budget_per_item}, {items_count})")
    def assert_cart_total_not_exceeds(self, budget_per_item: float, items_count: int) -> None:
        cart = self._pom(CartPage)
        cart.open_cart()
        total = cart.subtotal()
        threshold = budget_per_item * items_count
        save_screenshot(self.page, self.artifacts_dir, "cart_page")
        allure.attach(f"total={total}\nthreshold={threshold}", name="cart totals",
                      attachment_type=allure.attachment_type.TEXT)
        assert total <= threshold, f"cart total {total} exceeds threshold {threshold}"
