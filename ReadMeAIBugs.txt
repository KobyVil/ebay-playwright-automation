ReadMeAIBugs
============

Static review of an AI-generated Playwright test (no execution).


THE FAILING CODE
----------------

    from playwright.sync_api import sync_playwright
    from selenium import webdriver
    import time

    def test_search_functionality():
        browser = sync_playwright().start().chromium.launch()
        page = browser.new_page()
        page.goto("https://example.com")

        time.sleep(2)

        search_box = page.locator("#search")
        search_box.fill("playwright testing")

        page.locator(".button").click()

        time.sleep(3)

        results = page.locator(".result-item")

        browser.close()


FOUND ISSUES
------------

1. Redundant import: from selenium import webdriver

   Problem: The import is redundant, nothing in the test calls webdriver. If Selenium is not
   installed, the test fails with a missing-package exception (ModuleNotFoundError) before it
   even starts.

   Fix: Remove the import (and "import time" too, once the sleeps are gone).

       # remove
       from selenium import webdriver


2. browser.close() is not called from a finally section

   Problem: browser.close() is called directly at the end of the function. If the test fails in
   the middle, it is never reached the end and the browser stays open. In addition,
   sync_playwright().start() is never stopped.

   Fix: Use "with sync_playwright()" and close the browser in finally:

       with sync_playwright() as pw:
           browser = pw.chromium.launch()
           try:
               page = browser.new_page()
               page.goto("https://example.com")
               ...
           finally:
               browser.close()


3. Direct sleeps: time.sleep(2) and time.sleep(3)

   Problem: The sleeps are redundant and slow the test by 5 seconds. Playwright has auto-wait
   (up to 30 seconds by default) before fill, click and expect, so the test waits for the
   element only as long as needed.

   Fix: Remove the sleeps:

       page.locator("#search").fill("playwright testing")


4. Ambiguous locator: page.locator(".button").click()

   Problem: If there are several elements with the .button selector, Playwright does not know
   which one to click (strict mode violation).

   Fix: Use a role-based locator with an accessible name:

       page.get_by_role("button", name="Search").click()


5. The result is not tested

   Problem: results = page.locator(".result-item") only creates a locator. There is no
   assertion, so the test passes even if no result is returned.

   Fix:

       results = page.locator(".result-item")
       expect(results.first).to_be_visible()
       expect(results).not_to_have_count(0)


FINAL RESULT
------------

    from playwright.sync_api import sync_playwright, expect


    def test_search_functionality():
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            try:
                page = browser.new_page()
                page.goto("https://example.com")

                # page.locator("#search").fill("playwright testing")
                page.get_by_role("searchbox").fill("playwright testing")
                page.get_by_role("button", name="Search").click()

                results = page.locator(".result-item")
                expect(results.first).to_be_visible()
                expect(results).not_to_have_count(0)
            finally:
                browser.close()
