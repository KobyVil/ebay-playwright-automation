from __future__ import annotations

from utils.constants import HOME_PATH, SEARCH_BOX_LOC, SEARCH_BTN_LOC

from .base_page import BasePage


class HomePage(BasePage):
    PATH = HOME_PATH
    SEARCH_BOX = SEARCH_BOX_LOC
    SEARCH_BTN = SEARCH_BTN_LOC

    def search(self, query: str) -> None:
        self.dismiss_overlays()
        self.page.fill(self.SEARCH_BOX, query)
        self.page.press(self.SEARCH_BOX, "Enter")   # button is sometimes covered by a popup
        self.page.wait_for_load_state("domcontentloaded")
        self.wait_out_challenge()
