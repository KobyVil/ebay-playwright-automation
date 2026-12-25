# Business flow layer: the steps of the shopping scenario (login, search, add to cart,
# verify total). Tests talk to this class; it talks to the page objects in pages/.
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

log = logging.getLogger("ShoppingFlow")  # logger for the messages printed by this class

# 'any page object class', so _pom() returns the same type it was given
P = TypeVar("P", bound=BasePage)


class ShoppingFlow:
    # after this many too-expensive items, stop searching for replacements
    MAX_SKIPPED_ITEMS = 10

    # context = browser session (used to open new tabs), page = the main tab,
    # seed = makes the random variant choice repeatable between runs
    # runs once, when a ShoppingFlow is created
    def __init__(self, context: BrowserContext, page: Page, base_url: str,
                 artifacts_dir: Path, challenge_wait_ms: int = 45000, seed: Optional[int] = None):
        self.context = context
        self.page = page
        self.base_url = base_url
        self.artifacts_dir = artifacts_dir
        self.challenge_wait_ms = challenge_wait_ms
        self.rng = random.Random(seed)  # random generator used to pick item options
        # remembered from the last search, so we can fetch replacement items later
        self._results: Optional[SearchResultsPage] = None
        self._max_price: Optional[float] = None  # max price from the last search
        # item URLs already handed out, so the same item isn't picked twice
        self._tried: Set[str] = set() # Set as it does not allow duplicate items

    # create a page object on the main tab (or on another tab if given)
    def _pom(self, cls: Type[P], page: Optional[Page] = None) -> P:
        # 'page or self.page' = use the given tab, otherwise the main one
        return cls(page or self.page, self.base_url, self.challenge_wait_ms) #return a class of a page

    # Returns True only if we end up signed in. No credentials = stay a guest.
    @allure.step("login")
    def login(self, username: Optional[str], password: Optional[str]) -> bool:
        if not username or not password:  # missing username or password?
            log.info("no credentials, running as guest")
            return False
        login_page = self._pom(LoginPage)
        login_page.login(username, password)  # type the credentials and submit
        return login_page.is_logged_in()  # check that the sign-in really worked

    # remove everything from the cart
    @allure.step("clear cart")
    def clear_cart(self) -> None:
        self._pom(CartPage).empty_cart()  # the cart page does the work

    # Search by name, filter by max price and return up to 'limit' item URLs.
    # May return fewer than 'limit' (or none) if there aren't enough matches.
    # This filter looks at the item price only; shipping is checked when adding to cart.
    @allure.step("searchItemsByNameUnderPrice({query}, {max_price}, {limit})") # creating allure step
    def search_items_by_name_under_price(self, query: str, max_price: float, limit: int = 5) -> List[str]:
        self._pom(HomePage).open().search(query)  # open the home page and type the search word
        results = self._pom(SearchResultsPage) #after search => searchResult page is opened
        results.apply_max_price(max_price)
        urls = results.collect_links_under(max_price, limit)  # filter the results by price
        self._results, self._max_price = results, max_price  # collect the item links
        self._tried.update(urls)  # keep these for add_items_to_cart
        log.info("found %d/%d items: %s", len(urls), limit, urls)  # remember these URLs as already used
        # show the URLs in the Allure report
        allure.attach("\n".join(urls) or "(none)", name="item urls", attachment_type=allure.attachment_type.TEXT)
        return urls

    # Try to add as many items as there are URLs. Returns the URLs actually added.
    @allure.step("addItemsToCart({urls})")
    def add_items_to_cart(self, urls: List[str], max_price: Optional[float] = None) -> List[str]:
        # skip items where price + shipping > max_price and take the next one instead
        # default to the max price used in the last search
        max_price = self._max_price if max_price is None else max_price
        wanted = len(urls)  # how many items we would like to add
        # items waiting to be tried
        queue = list(urls)
        self._tried.update(urls)  # mark these URLs as used
        added: List[str] = []  # URLs that were added to the cart
        skipped = 0  # counter of items that were too expensive
        # keep going until we added enough items or ran out of options
        while len(added) < wanted:
            # queue is empty: fetch replacements for the skipped items,
            # unless we skipped too many or there is no search to continue from
            if not queue:
                if skipped >= self.MAX_SKIPPED_ITEMS or self._results is None or max_price is None:
                    break  # stop the loop
                # ask only for the number of items still missing
                queue = self._results.collect_links_under(max_price, wanted - len(added), exclude=self._tried)
                self._tried.update(queue)
                if not queue:  # nothing new was found
                    break
            url = queue.pop(0)  # take the first item out of the queue
            if self._add_item_if_within_price(url, len(added) + 1, max_price):  # try to add it
                added.append(url)  # success: remember it
            else:
                skipped += 1  # too expensive: count it
        if len(added) < wanted:  # did we end up with fewer items than we wanted?
            log.warning("added %d/%d items; %d skipped because price + shipping > %s",
                        len(added), wanted, skipped, max_price)
        # item tabs are closed by now, go back to the main tab
        self.page.bring_to_front()
        return added

    # Handle one item in its own tab. True = added, False = skipped as too expensive.
    # n is the item's number, used in logs and screenshot names.
    def _add_item_if_within_price(self, url: str, n: int, max_price: Optional[float]) -> bool:
        with allure.step(f"add item {n}: {url}"):  # groups the actions below into one step in the report
            # a new tab keeps the search results page untouched
            tab = self.context.new_page()
            try:
                item = self._pom(ItemPage, tab)
                item.goto(url)  # open the item page
                variants = item.choose_random_variants(self.rng)  # pick size, color, etc.
                title = item.title()
                # budget check: item price + shipping must fit under max_price
                if max_price is not None:
                    price, shipping = item.price(), item.shipping_cost()  # read both numbers from the page
                    # no readable price -> total is None -> the item is skipped
                    total = None if price is None else round(price + shipping, 2) #perform round of price + shipping untill xx.xx
                    # save the numbers in the report, to explain the decision
                    allure.attach(f"price={price}\nshipping={shipping}\ntotal={total}\nmax_price={max_price}\n"
                                  f"shipping row: {item.shipping_text() or '(none)'}",
                                  name="price check", attachment_type=allure.attachment_type.TEXT)
                    if total is None or total > max_price:  # too expensive, or price unknown
                        log.info("skipping '%s': price=%s + shipping=%s = %s > max %s",
                                 title, price, shipping, total, max_price)
                        # screenshot as proof; the item id (end of URL) is in the file name
                        save_screenshot(tab, self.artifacts_dir, f"skipped_item_{url.rstrip('/').rsplit('/', 1)[-1]}")
                        return False  # False = not added
                    log.info("item %d '%s' price=%s + shipping=%s = %s <= max %s",
                             n, title, price, shipping, total, max_price)
                log.info("item %d '%s' variants=%s", n, title, variants)
                # item passed the check
                item.add_to_cart()
                save_screenshot(tab, self.artifacts_dir, f"added_item_{n}")  # screenshot as proof
                return True  # True = added
            # close the tab in every case, also on errors
            finally:
                tab.close()

    # Final check: cart subtotal <= budget_per_item * number of items added.
    @allure.step("assertCartTotalNotExceeds({budget_per_item}, {items_count})")
    def assert_cart_total_not_exceeds(self, budget_per_item: float, items_count: int) -> None:
        cart = self._pom(CartPage)
        cart.open_cart()  # go to the cart
        total = cart.subtotal()  # read the subtotal
        threshold = budget_per_item * items_count  # the maximum we allow for the whole cart
        save_screenshot(self.page, self.artifacts_dir, "cart_page")
        allure.attach(f"total={total}\nthreshold={threshold}", name="cart totals",
                      attachment_type=allure.attachment_type.TEXT)
        # the test fails here if the cart is too expensive
        assert total <= threshold, f"cart total {total} exceeds threshold {threshold}"
