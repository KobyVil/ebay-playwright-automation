# paging tests with fake pages (no ebay)
import pytest
from playwright.sync_api import sync_playwright

from pages.search_results_page import SearchResultsPage

BASE = "https://fake.test"


def _card(item_id, price):
    return (f'<li class="su-item-card s-item-card"><a class="su-link su-item-card__title" '
            f'href="{BASE}/itm/{item_id}?trk=abc">Item {item_id}</a>'
            f'<span class="su-item-card__price">{price}</span></li>')


def _page(cards, next_page=None):
    nxt = f'<a class="pagination__next icon-link" href="{BASE}/sch/{next_page}">Next</a>' if next_page else ""
    return f'<html><body><ul class="srp-results">{"".join(cards)}</ul>{nxt}</body></html>'


PAGES = {
    "p1": _page([_card(1, "ILS 50.00"), _card(2, "ILS 300.00"), '<li class="s-item-card">ad</li>',
                 _card(3, "ILS 220.00")], "p2"),
    "p2": _page([_card(4, "ILS 10.00"), _card(5, "ILS 20.00 to ILS 400.00"), _card(6, "ILS 30.00")], "p3"),
    "p3": _page([_card(7, "ILS 40.00"), _card(8, "ILS 50.00")]),   # last page: no Next link
}


@pytest.fixture
def results_page():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.route("**/sch/*", lambda route: route.fulfill(
                status=200, content_type="text/html", body=PAGES[route.request.url.rsplit("/", 1)[1]]))
            page.goto(f"{BASE}/sch/p1")
            yield SearchResultsPage(page, BASE)
        finally:
            browser.close()


def ids(urls):
    return [u.rsplit("/", 1)[1] for u in urls]


def test_goes_to_next_pages_until_limit(results_page):
    urls = results_page.collect_links_under(max_price=220, limit=5)
    assert ids(urls) == ["1", "3", "4", "6", "7"]
    assert all("?" not in u for u in urls)


def test_returns_what_exists_when_pages_run_out(results_page):
    urls = results_page.collect_links_under(max_price=220, limit=10)
    assert ids(urls) == ["1", "3", "4", "6", "7", "8"]


def test_returns_empty_list_when_nothing_matches(results_page):
    assert results_page.collect_links_under(max_price=1, limit=5) == []


def test_stops_on_first_page_when_limit_reached(results_page):
    urls = results_page.collect_links_under(max_price=220, limit=2)
    assert ids(urls) == ["1", "3"]
    assert results_page.page.url.endswith("/sch/p1")
