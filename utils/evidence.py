from __future__ import annotations

import logging
import re
from pathlib import Path

import allure
from playwright.sync_api import Page

log = logging.getLogger("evidence")


def save_screenshot(page: Page, directory: Path, name: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (re.sub(r"[^\w.-]+", "_", name) + ".png")
    page.screenshot(path=str(path), full_page=True)
    allure.attach.file(str(path), name=name, attachment_type=allure.attachment_type.PNG)
    log.info("screenshot saved: %s", path)
    return path
