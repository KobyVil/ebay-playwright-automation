from __future__ import annotations

from typing import Iterable, List, Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from utils.constants import ITEM_PATH_MARKER, CARDS_LOC, CARD_PRICE_LOC, CARD_LINK_LOC, NEXT_PAGE_LOC, MAX_PRICE_INPUT_LOC
from utils.price import highest_price

from .base_page import BasePage


class SearchResultsPage(BasePage):
    CARDS = CARDS_LOC
    CARD_PRICE = CARD_PRICE_LOC
    CARD_LINK = CARD_LINK_LOC
    NEXT_PAGE = NEXT_PAGE_LOC
    MAX_PRICE_INPUT = MAX_PRICE_INPUT_LOC

    def apply_max_price(self, max_price: float) -> None:
        box = self.page.locator(self.MAX_PRICE_INPUT).first
        try:
            box.wait_for(state="visible", timeout=3000)
            box.fill(str(max_price))
            box.press("Enter")
            self.page.wait_for_load_state("domcontentloaded")
            self.wait_out_challenge()
            self.log.info("price filter applied through the UI")
            return
        except Exception:
            self.log.info("no price filter on page, using _udhi in url")
        parts = urlparse(self.page.url)
        query = dict(parse_qsl(parts.query))
        query["_udhi"] = str(max_price)
        self.goto(urlunparse(parts._replace(query=urlencode(query))))

    def collect_links_under(self, max_price: float, limit: int, exclude: Iterable[str] = ()) -> List[str]:
        found: List[str] = []
        seen = set(exclude)
        while True:
            self.page.wait_for_selector(f"xpath={self.CARDS}", timeout=30000)
            cards = self.page.locator(f"xpath={self.CARDS}")
            for i in range(cards.count()):
                card = cards.nth(i)
                price = self._price_of(card)
                link = self._link_of(card)
                if price is None or link is None or price > max_price:
                    continue
                if link in seen:
                    continue
                seen.add(link)
                found.append(link)
                if len(found) >= limit:
                    return found
            if not self._go_next():
                return found

    def _price_of(self, card) -> Optional[float]:
        price = card.locator(f"xpath={self.CARD_PRICE}")
        return highest_price(price.first.inner_text()) if price.count() else None

    def _link_of(self, card) -> Optional[str]:
        link = card.locator(f"xpath={self.CARD_LINK}")
        if not link.count():
            return None
        href = link.first.get_attribute("href") or ""
        # drop tracking params
        parts = urlparse(href)
        return urlunparse((parts.scheme, parts.netloc, parts.path, "", "", "")) if ITEM_PATH_MARKER in parts.path else None

    def _go_next(self) -> bool:
        nxt = self.page.locator(f"xpath={self.NEXT_PAGE}")
        if not nxt.count():
            return False
        self.log.info("moving to next results page")
        self.goto(nxt.first.get_attribute("href"))
        return True
