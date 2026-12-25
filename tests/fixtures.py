# Shared pytest fixtures: settings, browser setup/teardown, cart cleanup,
# credentials and the data-driven parametrization.
from __future__ import annotations

import logging
import os
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from flows.shopping_flow import ShoppingFlow
from utils.config import ROOT, load_scenarios, load_settings
from utils.constants import BASE_URL

log = logging.getLogger("fixtures")  # logger for the messages from this file


# settings.yaml is loaded once for the whole run
@pytest.fixture(scope="session")
def settings():
    return load_settings()  # read config/settings.yaml


# opens the browser, gives the test a ShoppingFlow and closes everything at the end
@pytest.fixture
def flow(settings, request):
    # scenario id from the yaml (e.g. shoes_under_220), used as the artifacts folder name
    scenario_id = request.node.callspec.id if hasattr(request.node, "callspec") else request.node.name
    # folder for screenshots and trace of this scenario
    artifacts = ROOT / settings["artifacts_dir"] / scenario_id
    log.info("scenario %s, artifacts in %s", scenario_id, artifacts)
    with sync_playwright() as pw:  # start Playwright; it stops by itself when the block ends
        # the environment variable wins over settings.yaml
        cdp_url = os.getenv("EBAY_CDP_URL") or settings.get("cdp_url")
        if cdp_url:  # use a chrome started with --remote-debugging-port
            browser = pw.chromium.connect_over_cdp(cdp_url)
            context = browser.contexts[0]  # otherwise start a new browser
        else:
            browser = pw.chromium.launch(headless=settings["headless"], slow_mo=settings["slow_mo_ms"])
            # fresh session: no cookies, fixed screen size
            context = browser.new_context(locale=settings["locale"], viewport={"width": 1440, "height": 900})
        context.set_default_timeout(settings["timeout_ms"])  # default wait time for every action
        # trace.zip can be opened with: playwright show-trace <path>
        context.tracing.start(screenshots=True, snapshots=True)  # start recording a trace for debugging
        page = context.new_page()  # open a tab
        try:
            # test runs here
            yield ShoppingFlow(context, page, BASE_URL, artifacts,
                               settings["challenge_wait_ms"], seed=42)
        finally:
            # runs also when the test fails
            artifacts.mkdir(parents=True, exist_ok=True)  # create the folder if it doesn't exist
            context.tracing.stop(path=str(artifacts / "trace.zip"))  # save the trace file
            if not cdp_url:  # don't close the user's own chrome window
                context.close()
            browser.close()  # close the browser connection


# empty the cart before the test, in case the last run didn't clean it
@pytest.fixture
def clear_cart_before(flow, credentials):
    # login first - user cart and guest cart are not the same
    flow.login(*credentials)
    flow.clear_cart()


# empty the cart after the test (pass or fail)
@pytest.fixture
def clear_cart_after(flow):
    yield  # the test runs here; the lines below run after it
    # only log the error here, the test result is already known
    try:
        flow.clear_cart()  # remove all items
    except Exception as exc:
        log.warning("failed to clear cart: %s", exc)


# from env vars, never in the repo. no credentials = guest
@pytest.fixture
def credentials():
    # returns (username, password); each is None if not set
    return os.getenv("EBAY_USER"), os.getenv("EBAY_PASS")


# runs every test that has a "scenario" arg once per scenario in search_scenarios.yaml
def pytest_generate_tests(metafunc):
    print(f'metafunc: {metafunc.fixturenames}')
    if "scenario" in metafunc.fixturenames:  # does this test ask for a 'scenario'?
        scenarios = load_scenarios()  # read the list from the yaml file
        # one test run per scenario, named by its id
        metafunc.parametrize("scenario", scenarios, ids=lambda s: s["id"])

