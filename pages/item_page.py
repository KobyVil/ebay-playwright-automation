from __future__ import annotations

import random
from typing import Dict, Optional

from .base_page import BasePage

from utils.constants import (ADD_TO_CART_LOC, ITEM_PRICE_APPROX_LOC, ITEM_PRICE_LOC, LISTBOX_BUTTONS_LOC,
                             LISTBOX_OPTIONS_LOC, NATIVE_SELECTS_LOC, SHIPPING_LOC, TITLE_LOC)
from utils.price import highest_price, shipping_cost


class ItemPage(BasePage):
    NATIVE_SELECTS = NATIVE_SELECTS_LOC
    LISTBOX_BUTTONS = LISTBOX_BUTTONS_LOC
    LISTBOX_OPTIONS = LISTBOX_OPTIONS_LOC
    ADD_TO_CART = ADD_TO_CART_LOC
    TITLE = TITLE_LOC
    PRICE = ITEM_PRICE_LOC
    PRICE_APPROX = ITEM_PRICE_APPROX_LOC
    SHIPPING = SHIPPING_LOC

    def title(self) -> str:
        loc = self.page.locator(f"xpath={self.TITLE}")
        return loc.first.inner_text().strip() if loc.count() else self.page.title()

    def price(self) -> Optional[float]:
        # approx price is in local currency, so check it first
        for locator in (self.PRICE_APPROX, self.PRICE):
            loc = self.page.locator(f"xpath={locator}")
            if loc.count() and loc.first.is_visible():
                value = highest_price(loc.first.inner_text())
                if value is not None:
                    return value
        return None

    def shipping_text(self) -> str:
        loc = self.page.locator(f"xpath={self.SHIPPING}")
        return loc.first.inner_text().strip() if loc.count() else ""

    def shipping_cost(self) -> float:
        return shipping_cost(self.shipping_text())

    def choose_random_variants(self, rng: random.Random) -> Dict[str, str]:
        chosen: Dict[str, str] = {}
        selects = self.page.locator(f"xpath={self.NATIVE_SELECTS}")
        for i in range(selects.count()):
            sel = selects.nth(i)
            if not sel.is_visible():  # hidden select behind a listbox
                continue
            options = [
                (o.get_attribute("value"), o.inner_text().strip())
                for o in sel.locator("option:not([disabled])").all()
                if (o.get_attribute("value") or "") not in ("", "-1")
            ]
            if options:
                value, label = rng.choice(options)
                sel.select_option(value=value)
                chosen[f"select_{i}"] = label
        buttons = self.page.locator(f"xpath={self.LISTBOX_BUTTONS}")
        for i in range(buttons.count()):
            buttons.nth(i).click()
            options = self.page.locator(f"xpath={self.LISTBOX_OPTIONS}").locator("visible=true")
            candidates = [options.nth(k) for k in range(options.count())
                          if not options.nth(k).inner_text().strip().lower().startswith("select")]
            if candidates:
                pick = rng.choice(candidates)
                chosen[f"listbox_{i}"] = pick.inner_text().strip().splitlines()[0]
                pick.click()
            self.page.keyboard.press("Escape")
        return chosen

    def add_to_cart(self) -> None:
        self.page.locator(f"xpath={self.ADD_TO_CART}").first.click()
        # goes to cart page or opens a popup
        self.page.wait_for_function(
            "() => location.hostname.startsWith('cart.') || document.querySelector('[class*=atc-overlay], [role=dialog], .x-atc-action__overlay') !== null"
            " || document.body.innerText.includes('Added to cart')",
            timeout=30000,
        )
