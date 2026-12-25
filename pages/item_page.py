# A single product page: read title, price and shipping, pick variants, add to cart.
from __future__ import annotations

import random
from typing import Dict, Optional

from .base_page import BasePage

from utils.constants import (ADD_TO_CART_LOC, ITEM_PRICE_APPROX_LOC, ITEM_PRICE_LOC, LISTBOX_BUTTONS_LOC,
                             LISTBOX_OPTIONS_LOC, NATIVE_SELECTS_LOC, SHIPPING_LOC, TITLE_LOC)
from utils.price import highest_price, shipping_cost


class ItemPage(BasePage):
    NATIVE_SELECTS = NATIVE_SELECTS_LOC  # plain <select> dropdowns for size, color, etc.
    LISTBOX_BUTTONS = LISTBOX_BUTTONS_LOC  # buttons that open a custom dropdown
    LISTBOX_OPTIONS = LISTBOX_OPTIONS_LOC  # the options inside an open dropdown
    ADD_TO_CART = ADD_TO_CART_LOC  # the 'Add to cart' button
    TITLE = TITLE_LOC  # item title
    PRICE = ITEM_PRICE_LOC  # item price
    PRICE_APPROX = ITEM_PRICE_APPROX_LOC  # price converted to your local currency
    SHIPPING = SHIPPING_LOC  # shipping details row

    # item title, falls back to the browser tab title
    def title(self) -> str:
        loc = self.page.locator(f"xpath={self.TITLE}")  # find the title element
        return loc.first.inner_text().strip() if loc.count() else self.page.title()  # use its text if found

    # price as a number, or None if no price is visible.
    # For a price range we take the highest value.
    def price(self) -> Optional[float]:
        # approx price is in local currency, so check it first
        for locator in (self.PRICE_APPROX, self.PRICE):  # try both price elements, one after the other
            loc = self.page.locator(f"xpath={locator}")  # find the price element
            if loc.count() and loc.first.is_visible():  # use it only if it is on screen
                value = highest_price(loc.first.inner_text())  # turn the text into a number
                if value is not None:
                    return value  # found a price, stop here
        return None

    # raw text of the shipping row, empty if there is none
    def shipping_text(self) -> str:
        loc = self.page.locator(f"xpath={self.SHIPPING}")  # find the shipping row
        return loc.first.inner_text().strip() if loc.count() else ""

    # shipping as a number; a missing row counts as 0
    def shipping_cost(self) -> float:
        return shipping_cost(self.shipping_text())  # read the text, then turn it into a number

    # Pick a random size / color / etc. so 'Add to cart' is allowed.
    # eBay uses two kinds of pickers: a plain <select> and a custom dropdown (listbox).
    # Returns what was chosen, for the logs.
    def choose_random_variants(self, rng: random.Random) -> Dict[str, str]:
        chosen: Dict[str, str] = {}  # what we picked, e.g. {'select_0': 'Red'}
        selects = self.page.locator(f"xpath={self.NATIVE_SELECTS}")  # all <select> elements on the page
        # 1. plain <select> dropdowns
        for i in range(selects.count()):  # go over them one by one
            sel = selects.nth(i)
            if not sel.is_visible():  # hidden select behind a listbox
                continue
            # (value, label) pairs, without the disabled and placeholder options
            options = [
                (o.get_attribute("value"), o.inner_text().strip())
                for o in sel.locator("option:not([disabled])").all()
                if (o.get_attribute("value") or "") not in ("", "-1")
            ]
            if options:  # is there anything to pick?
                value, label = rng.choice(options)  # random choice
                sel.select_option(value=value)  # select it on the page
                chosen[f"select_{i}"] = label  # remember it
        # 2. custom listbox dropdowns: open, pick a visible option, close
        buttons = self.page.locator(f"xpath={self.LISTBOX_BUTTONS}")
        for i in range(buttons.count()):  # go over the dropdown buttons one by one
            buttons.nth(i).click()  # open the dropdown
            # only the options that are visible now
            options = self.page.locator(f"xpath={self.LISTBOX_OPTIONS}").locator("visible=true")
            # skip the 'Select ...' placeholder
            candidates = [options.nth(k) for k in range(options.count())
                          if not options.nth(k).inner_text().strip().lower().startswith("select")]
            if candidates:  # is there anything to pick?
                pick = rng.choice(candidates)  # random choice
                # remember the first line of its text
                chosen[f"listbox_{i}"] = pick.inner_text().strip().splitlines()[0]
                pick.click()  # select it
            self.page.keyboard.press("Escape")  # close the dropdown
        return chosen

    # click 'Add to cart' and wait for a sign that it worked
    def add_to_cart(self) -> None:
        self.page.locator(f"xpath={self.ADD_TO_CART}").first.click()  # click the button
        # goes to cart page or opens a popup
        # wait until one of these happens: cart page, popup, or 'Added to cart' text
        self.page.wait_for_function(
            "() => location.hostname.startsWith('cart.') || document.querySelector('[class*=atc-overlay], [role=dialog], .x-atc-action__overlay') !== null"
            " || document.body.innerText.includes('Added to cart')",
            timeout=30000,  # fail after 30 seconds
        )
