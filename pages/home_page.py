# eBay home page: only what we need, which is running a search.
from __future__ import annotations

from utils.constants import HOME_PATH, SEARCH_BOX_LOC, SEARCH_BTN_LOC

from .base_page import BasePage


class HomePage(BasePage):
    PATH = HOME_PATH  # the home page path
    SEARCH_BOX = SEARCH_BOX_LOC  # the search input field
    SEARCH_BTN = SEARCH_BTN_LOC  # the search button (not used, we press Enter instead)

    # type the query and submit it
    def search(self, query: str) -> None:
        self.dismiss_overlays()  # close popups that could block the search box
        self.page.fill(self.SEARCH_BOX, query)  # type the search word
        self.page.press(self.SEARCH_BOX, "Enter")   # button is sometimes covered by a popup
        self.page.wait_for_load_state("domcontentloaded")  # wait for the results page
        self.wait_out_challenge()  # wait if eBay shows its check page
