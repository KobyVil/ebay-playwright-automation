from __future__ import annotations

import logging
from typing import Optional

from playwright.sync_api import Page

from utils.constants import CHALLENGE_TITLE, CHALLENGE_URL_MARKER, HOME_PATH


class BasePage:
    PATH = HOME_PATH

    def __init__(self, page: Page, base_url: str, challenge_wait_ms: int = 45000):
        self.page = page
        self.base_url = base_url.rstrip("/")
        self.challenge_wait_ms = challenge_wait_ms
        self.log = logging.getLogger(type(self).__name__)

    # open base_url
    def open(self, path: Optional[str] = None) -> "BasePage":
        self.goto(self.base_url + (path or self.PATH)) # self.PATH = HOME_PATH
        return self

    # navgate to base_url => wait until it reaches "domcontentloaded" dom state => wait until solve CAPTCHA challenge
    def goto(self, url: str) -> None:
        self.page.goto(url, wait_until="domcontentloaded")
        self.wait_out_challenge()

    def wait_out_challenge(self) -> None:
        # eBay sometimes shows a 'checking your browser' page, it goes away by itself
        if CHALLENGE_URL_MARKER not in self.page.url and CHALLENGE_TITLE not in self.page.title():
            return
        self.log.info("eBay browser check shown, waiting for it to finish")
        self.page.wait_for_function(
            "marker => !location.href.includes(marker)", arg=CHALLENGE_URL_MARKER, timeout=self.challenge_wait_ms
        )
        self.page.wait_for_load_state("domcontentloaded")

    def dismiss_overlays(self) -> None:
        # close ship-to / cookies popups if open
        dialog = self.page.locator("[role=dialog][aria-hidden=false]:visible, [role=dialog]:not([hidden]):visible")
        if dialog.count():
            self.page.keyboard.press("Escape")
            if dialog.count():
                close = dialog.first.locator("button[aria-label*='lose']")
                if close.count():
                    close.first.click()
