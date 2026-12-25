# Parent of all page objects: navigation, eBay's browser check and popups.
from __future__ import annotations  # lets us write type hints in the newer style

import logging
from typing import Optional

from playwright.sync_api import Page

from utils.constants import CHALLENGE_TITLE, CHALLENGE_URL_MARKER, HOME_PATH


class BasePage:
    # each page overrides this with its own path
    PATH = HOME_PATH

    # challenge_wait_ms = how long to wait for eBay's browser check to finish
    def __init__(self, page: Page, base_url: str, challenge_wait_ms: int = 45000):
        self.page = page  # the browser tab this object works with
        self.base_url = base_url.rstrip("/")  # remove a trailing '/' to avoid '//' when adding paths
        self.challenge_wait_ms = challenge_wait_ms  # timeout in milliseconds
        # logger named after the concrete page class, e.g. 'CartPage'
        self.log = logging.getLogger(type(self).__name__)

    # open base_url
    def open(self, path: Optional[str] = None) -> "BasePage":
        self.goto(self.base_url + (path or self.PATH)) # self.PATH = HOME_PATH
        return self  # return the page itself, so calls can be chained: open().search()

    # navgate to base_url => wait until it reaches "domcontentloaded" dom state => wait until solve CAPTCHA challenge
    def goto(self, url: str) -> None:
        self.page.goto(url, wait_until="domcontentloaded")  # load the URL
        self.wait_out_challenge()  # wait if eBay shows its check page

    # call after every navigation; does nothing when there is no check page
    def wait_out_challenge(self) -> None:
        # eBay sometimes shows a 'checking your browser' page, it goes away by itself
        # neither the URL nor the title looks like the check page?
        if CHALLENGE_URL_MARKER not in self.page.url and CHALLENGE_TITLE not in self.page.title():
            return  # nothing to wait for
        # write to the log, so we know why the test is waiting
        self.log.info("eBay browser check shown, waiting for it to finish")
        self.page.wait_for_function(  # wait until the URL is no longer the check page
            "marker => !location.href.includes(marker)", arg=CHALLENGE_URL_MARKER, timeout=self.challenge_wait_ms
        )
        self.page.wait_for_load_state("domcontentloaded")  # then wait for the real page to load

    # best effort: try Escape first, then the dialog's close button
    def dismiss_overlays(self) -> None:
        # close ship-to / cookies popups if open
        dialog = self.page.locator("[role=dialog][aria-hidden=false]:visible, [role=dialog]:not([hidden]):visible")
        # checks the count of dialog elements
        if dialog.count(): #if more than 0
            self.page.keyboard.press("Escape") #press on escape key
            if dialog.count():
                close = dialog.first.locator("button[aria-label*='lose']") #search the first close element
                if close.count(): #if close count > 0
                    close.first.click() #click on first close element
