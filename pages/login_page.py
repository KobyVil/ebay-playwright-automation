from __future__ import annotations

from utils.constants import LOGIN_PATH, USER_LOC, CONTINUE_LOC, PASSWORD_LOC, SUBMIT_LOC, GREETING_LOC

from .base_page import BasePage


class LoginPage(BasePage):
    PATH = LOGIN_PATH
    USER = USER_LOC
    CONTINUE = CONTINUE_LOC
    PASSWORD = PASSWORD_LOC
    SUBMIT = SUBMIT_LOC
    GREETING = GREETING_LOC # 'Hi <name>!' in the header when signed in

    def login(self, username: str, password: str) -> None:
        self.open()
        self.page.fill(self.USER, username)
        self.page.click(self.CONTINUE)
        self.page.fill(self.PASSWORD, password)
        self.page.click(self.SUBMIT)
        self.page.wait_for_url(lambda u: "signin" not in u, timeout=60000)

    def is_logged_in(self) -> bool:
        return self.page.locator(self.GREETING).count() > 0 and "Sign in" not in (
            self.page.locator(self.GREETING).first.inner_text()
        )
