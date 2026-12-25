# The shopping cart page: empty it and read the subtotal.
from __future__ import annotations

from typing import Optional

from utils.price import parse_prices

from .base_page import BasePage
from utils.constants import CART_URL, HOME_PATH, SUBTOTAL_LABEL_LOC, REMOVE_BTN_LOC



class CartPage(BasePage):
    PATH = HOME_PATH  # the cart is opened by full URL, so this path is not really used
    SUBTOTAL_LABEL = SUBTOTAL_LABEL_LOC  # XPath of the 'Subtotal' label

    # the cart lives on its own domain, so we go to the full CART_URL
    def open_cart(self) -> None:
        self.goto(CART_URL)  # go to the cart
        self.page.wait_for_load_state("load")  # wait until the page fully loads

    # click 'Remove' one item at a time until no Remove buttons are left
    def empty_cart(self) -> None:
        self.open_cart()  # start from the cart page
        #collects all elements of "REMOVE_BTN_LOC"
        remove = self.page.locator(REMOVE_BTN_LOC)
        # works until remove count > 0
        while remove.count():
            # remember the count, then wait until it goes down
            before = remove.count()
            remove.first.click()  # click the first 'Remove'
            
            self.page.wait_for_function(  # wait until the page has fewer 'Remove' buttons/links than before
                "n => document.querySelectorAll(\"button, a\").length >= 0 && "
                "[...document.querySelectorAll('button,a')].filter(e => e.textContent.trim() === 'Remove').length < n",
                arg=before, timeout=15000)  # give up after 15 seconds

    # Text that holds the amount next to the 'Subtotal' label, or None.
    def subtotal_text(self) -> Optional[str]:
        label = self.page.locator(f"xpath={self.SUBTOTAL_LABEL}").first  # find the 'Subtotal' label
        label.wait_for(state="visible", timeout=30000)  # wait up to 30 seconds for it to appear
        row = label  # start at the label
        for _ in range(4):  # go up until we find the amount
            row = row.locator("xpath=..")  # move to the parent element
            text = row.inner_text().replace("Subtotal", "").strip()  # its text without the word 'Subtotal'
            if parse_prices(text):  # does the text contain a number?
                return text
        return None  # no amount found

    # Subtotal as a number. Fails the test if it can't be read.
    def subtotal(self) -> float:
        text = self.subtotal_text() or ""  # empty string if nothing was found
        values = parse_prices(text)  # all the numbers in the text
        if not values:  # no numbers at all?
            raise AssertionError(f"could not read a price next to the 'Subtotal' label: {text!r}")
        # the last number in the row is the amount (earlier ones may be an item count)
        return values[-1]
