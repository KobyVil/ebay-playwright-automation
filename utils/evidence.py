# Screenshots as test evidence.
from __future__ import annotations

import logging
import re
from pathlib import Path

import allure
from playwright.sync_api import Page

log = logging.getLogger("evidence")  # logger for the messages from this file


# Save a full-page screenshot, attach it to the Allure report, return its path.
def save_screenshot(page: Page, directory: Path, name: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)  # create the folder if needed
    # replace characters that aren't safe in a file name
    path = directory / (re.sub(r"[^\w.-]+", "_", name) + ".png")
    page.screenshot(path=str(path), full_page=True)  # full_page = the whole page, not only the visible part
    # add the picture to the report
    allure.attach.file(str(path), name=name, attachment_type=allure.attachment_type.PNG)
    log.info("screenshot saved: %s", path)
    return path
