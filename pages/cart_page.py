from __future__ import annotations

from typing import Optional

from utils.price import parse_prices

from .base_page import BasePage
from utils.constants import CART_URL, HOME_PATH, SUBTOTAL_LABEL_LOC, REMOVE_BTN_LOC



class CartPage(BasePage):
    PATH = HOME_PATH
    SUBTOTAL_LABEL = SUBTOTAL_LABEL_LOC

    def open_cart(self) -> None:
        self.goto(CART_URL)
        self.page.wait_for_load_state("load")

    def empty_cart(self) -> None:
        self.open_cart()
        remove = self.page.locator(REMOVE_BTN_LOC)
        while remove.count():
            before = remove.count()
            remove.first.click()
            self.page.wait_for_function(
                "n => document.querySelectorAll(\"button, a\").length >= 0 && "
                "[...document.querySelectorAll('button,a')].filter(e => e.textContent.trim() === 'Remove').length < n",
                arg=before, timeout=15000)

    def subtotal_text(self) -> Optional[str]:
        label = self.page.locator(f"xpath={self.SUBTOTAL_LABEL}").first
        label.wait_for(state="visible", timeout=30000)
        row = label
        for _ in range(4):  # go up until we find the amount
            row = row.locator("xpath=..")
            text = row.inner_text().replace("Subtotal", "").strip()
            if parse_prices(text):
                return text
        return None

    def subtotal(self) -> float:
        text = self.subtotal_text() or ""
        values = parse_prices(text)
        if not values:
            raise AssertionError(f"could not read a price next to the 'Subtotal' label: {text!r}")
        return values[-1]
