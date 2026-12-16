from __future__ import annotations

import logging
import os
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

from flows.shopping_flow import ShoppingFlow
from utils.config import ROOT, load_scenarios, load_settings
from utils.constants import BASE_URL

log = logging.getLogger("fixtures")


# settings.yaml is loaded once for the whole run
@pytest.fixture(scope="session")
def settings():
    return load_settings()


# opens the browser, gives the test a ShoppingFlow and closes everything at the end
@pytest.fixture
def flow(settings, request):
    # scenario id from the yaml (e.g. shoes_under_220), used as the artifacts folder name
    scenario_id = request.node.callspec.id if hasattr(request.node, "callspec") else request.node.name
    artifacts = ROOT / settings["artifacts_dir"] / scenario_id
    log.info("scenario %s, artifacts in %s", scenario_id, artifacts)
    with sync_playwright() as pw:
        cdp_url = os.getenv("EBAY_CDP_URL") or settings.get("cdp_url")
        if cdp_url:  # use a chrome started with --remote-debugging-port
            browser = pw.chromium.connect_over_cdp(cdp_url)
            context = browser.contexts[0]
        else:
            browser = pw.chromium.launch(headless=settings["headless"], slow_mo=settings["slow_mo_ms"])
            context = browser.new_context(locale=settings["locale"], viewport={"width": 1440, "height": 900})
        context.set_default_timeout(settings["timeout_ms"])
        # trace.zip can be opened with: playwright show-trace <path>
        context.tracing.start(screenshots=True, snapshots=True)
        page = context.new_page()
        try:
            # test runs here
            yield ShoppingFlow(context, page, BASE_URL, artifacts,
                               settings["challenge_wait_ms"], seed=42)
        finally:
            # runs also when the test fails
            artifacts.mkdir(parents=True, exist_ok=True)
            context.tracing.stop(path=str(artifacts / "trace.zip"))
            if not cdp_url:  # don't close the user's own chrome window
                context.close()
            browser.close()


# empty the cart before the test, in case the last run didn't clean it
@pytest.fixture
def clear_cart_before(flow, credentials):
    # login first - user cart and guest cart are not the same
    flow.login(*credentials)
    flow.clear_cart()


# empty the cart after the test (pass or fail)
@pytest.fixture
def clear_cart_after(flow):
    yield
    # only log the error here, the test result is already known
    try:
        flow.clear_cart()
    except Exception as exc:
        log.warning("failed to clear cart: %s", exc)


# from env vars, never in the repo. no credentials = guest
@pytest.fixture
def credentials():
    return os.getenv("EBAY_USER"), os.getenv("EBAY_PASS")


# runs every test that has a "scenario" arg once per scenario in search_scenarios.yaml
def pytest_generate_tests(metafunc):
    if "scenario" in metafunc.fixturenames:
        scenarios = load_scenarios()
        metafunc.parametrize("scenario", scenarios, ids=lambda s: s["id"])

