# Search results: apply the price filter and collect item links, page by page.
from __future__ import annotations

from typing import Iterable, List, Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from utils.constants import (ITEM_PATH_MARKER, CARDS_LOC, CARD_PRICE_LOC, CARD_LINK_LOC, NEXT_PAGE_LOC,
                             MAX_PRICE_INPUT_LOC, PLACEHOLDER_ITEM_PATH)
from utils.price import highest_price

from .base_page import BasePage


class SearchResultsPage(BasePage):
    CARDS = CARDS_LOC  # one result 'card' = one item in the list
    CARD_PRICE = CARD_PRICE_LOC  # price inside a card
    CARD_LINK = CARD_LINK_LOC  # link inside a card
    NEXT_PAGE = NEXT_PAGE_LOC  # 'Next page' link
    MAX_PRICE_INPUT = MAX_PRICE_INPUT_LOC  # 'maximum price' filter input

    # Filter results by max price. Uses the filter box on the page, and if that
    # fails, adds the price to the URL (_udhi is eBay's 'max price' parameter).
    def apply_max_price(self, max_price: float) -> None:
        box = self.page.locator(self.MAX_PRICE_INPUT).first  # find the price filter box
        try:  # try the on-screen filter first
            box.wait_for(state="visible", timeout=3000)  # wait up to 3 seconds for the box
            box.fill(str(max_price))  # type the price
            box.press("Enter")  # submit
            self.page.wait_for_load_state("domcontentloaded")
            self.wait_out_challenge()
            self.log.info("price filter applied through the UI")
            return  # done, skip the URL method below
        except Exception:  # the box wasn't there or didn't work
            self.log.info("no price filter on page, using _udhi in url")
        parts = urlparse(self.page.url)  # split the current URL into its parts
        query = dict(parse_qsl(parts.query))  # the part after '?' as a dictionary
        query["_udhi"] = str(max_price)  # add the max price
        self.goto(urlunparse(parts._replace(query=urlencode(query))))  # build the new URL and open it

    # Return up to 'limit' item URLs priced at or below max_price, moving to the
    # next results page when needed. URLs in 'exclude' are ignored.
    def collect_links_under(self, max_price: float, limit: int, exclude: Iterable[str] = ()) -> List[str]:
        found: List[str] = []  # item URLs collected so far
        seen = set(exclude)  # URLs we must not take again
        while True:  # loop over the result pages
            # wait for the results to appear
            # wait for the first card that is visible (the very first card can be a hidden placeholder)
            self.page.locator(f"xpath={self.CARDS}").locator("visible=true").first.wait_for(timeout=30000)
            cards = self.page.locator(f"xpath={self.CARDS}")  # all cards on this page
            for i in range(cards.count()):  # go over them one by one
                card = cards.nth(i)
                price = self._price_of(card)  # item price, or None
                link = self._link_of(card)  # item URL, or None
                # skip ads / cards without a price or link, and items that cost too much
                if price is None or link is None or price > max_price:
                    continue
                # skip duplicates and excluded items
                if link in seen:
                    continue
                seen.add(link)  # remember it
                found.append(link)  # keep it
                if len(found) >= limit:  # collected enough?
                    return found
            # no next page: return what we have
            if not self._go_next():
                return found

    # price of one result card (highest value for a range), or None
    def _price_of(self, card) -> Optional[float]:
        price = card.locator(f"xpath={self.CARD_PRICE}")  # find the price element
        # read all price spans: a range like 'ILS 57 to ILS 90' can be split into several
        return highest_price(" ".join(price.all_inner_texts()))

    # clean item URL of one result card, or None if it isn't an item link
    def _link_of(self, card) -> Optional[str]:
        link = card.locator(f"xpath={self.CARD_LINK}")  # find the link element
        if not link.count():  # card without a link
            return None
        href = link.first.get_attribute("href") or ""  # the URL it points to
        # drop tracking params
        parts = urlparse(href)  # split the URL into parts
        if parts.path == PLACEHOLDER_ITEM_PATH:  # not a real item
            return None
        # rebuild it without '?...', only for item pages
        return urlunparse((parts.scheme, parts.netloc, parts.path, "", "", "")) if ITEM_PATH_MARKER in parts.path else None

    # open the next results page; False when we are on the last one
    def _go_next(self) -> bool:
        nxt = self.page.locator(f"xpath={self.NEXT_PAGE}")  # find the 'Next' link
        if not nxt.count():  # no link = last page
            return False
        self.log.info("moving to next results page")
        self.goto(nxt.first.get_attribute("href"))  # open the next page
        return True  # we moved forward
