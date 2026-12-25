# Sign-in page. eBay asks for the username first and the password on a second step.
from __future__ import annotations

from utils.constants import LOGIN_PATH, USER_LOC, CONTINUE_LOC, PASSWORD_LOC, SUBMIT_LOC, GREETING_LOC

from .base_page import BasePage


class LoginPage(BasePage):
    PATH = LOGIN_PATH  # sign-in page path
    USER = USER_LOC  # username field
    CONTINUE = CONTINUE_LOC  # 'Continue' button
    PASSWORD = PASSWORD_LOC  # password field
    SUBMIT = SUBMIT_LOC  # 'Sign in' button
    GREETING = GREETING_LOC # 'Hi <name>!' in the header when signed in

    # fill username -> Continue -> fill password -> Sign in
    def login(self, username: str, password: str) -> None:
        self.open()  # go to the sign-in page
        self.page.fill(self.USER, username)  # type the username
        self.page.click(self.CONTINUE)  # go to the password step
        self.page.fill(self.PASSWORD, password)  # type the password
        self.page.click(self.SUBMIT)  # submit the form
        # login is done once we leave the sign-in URL
        self.page.wait_for_url(lambda u: "signin" not in u, timeout=60000)

    # signed in = the header greeting exists and doesn't say 'Sign in'
    def is_logged_in(self) -> bool:
        # True only if both conditions hold
        return self.page.locator(self.GREETING).count() > 0 and "Sign in" not in (
            self.page.locator(self.GREETING).first.inner_text()
        )
