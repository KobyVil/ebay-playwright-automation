# paging tests with fake pages (no ebay)
import pytest
from playwright.sync_api import sync_playwright

from pages.search_results_page import SearchResultsPage

BASE = "https://fake.test"  # fake website address; nothing is really sent there


# HTML of one search result card
def _card(item_id, price):
    # builds the HTML text with the item id and price
    return (f'<li class="su-item-card s-item-card"><a class="su-link su-item-card__title" '
            f'href="{BASE}/itm/{item_id}?trk=abc">Item {item_id}</a>'
            f'<span class="su-item-card__price">{price}</span></li>')


# HTML of one results page, with a 'Next' link if next_page is given
def _page(cards, next_page=None):
    # the 'Next' link, or nothing on the last page
    nxt = f'<a class="pagination__next icon-link" href="{BASE}/sch/{next_page}">Next</a>' if next_page else ""
    return f'<html><body><ul class="srp-results">{"".join(cards)}</ul>{nxt}</body></html>'


# three fake result pages; includes an ad card without a price and a price range
PAGES = {
    "p1": _page([_card(1, "ILS 50.00"), _card(2, "ILS 300.00"), '<li class="s-item-card">ad</li>',
                 _card(3, "ILS 220.00")], "p2"),
    "p2": _page([_card(4, "ILS 10.00"), _card(5, "ILS 20.00 to ILS 400.00"), _card(6, "ILS 30.00")], "p3"),
    "p3": _page([_card(7, "ILS 40.00"), _card(8, "ILS 50.00")]),   # last page: no Next link
}


# real headless browser, but requests are answered with the fake pages above
@pytest.fixture
def results_page():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)  # headless = no browser window
        try:
            page = browser.new_page()
            # catch requests to /sch/* and return our HTML
            page.route("**/sch/*", lambda route: route.fulfill(
                status=200, content_type="text/html", body=PAGES[route.request.url.rsplit("/", 1)[1]]))
            page.goto(f"{BASE}/sch/p1")  # open the first page
            yield SearchResultsPage(page, BASE)  # give the page object to the test
        finally:
            browser.close()  # always close the browser


# shorten URLs to item ids, to keep the asserts readable
def ids(urls):
    return [u.rsplit("/", 1)[1] for u in urls]  # the last part of each URL is the item id


# collects across pages until the limit; tracking params are removed
def test_goes_to_next_pages_until_limit(results_page):
    urls = results_page.collect_links_under(max_price=220, limit=5)
    assert ids(urls) == ["1", "3", "4", "6", "7"]
    assert all("?" not in u for u in urls)


# limit is higher than the number of matches
def test_returns_what_exists_when_pages_run_out(results_page):
    urls = results_page.collect_links_under(max_price=220, limit=10)
    assert ids(urls) == ["1", "3", "4", "6", "7", "8"]


# no item is cheap enough
def test_returns_empty_list_when_nothing_matches(results_page):
    assert results_page.collect_links_under(max_price=1, limit=5) == []


# enough items on page 1, so no paging happens
def test_stops_on_first_page_when_limit_reached(results_page):
    urls = results_page.collect_links_under(max_price=220, limit=2)
    assert ids(urls) == ["1", "3"]
    assert results_page.page.url.endswith("/sch/p1")


# HTML of one result card in eBay's newer layout; a price range is split into several spans
def _new_card(item_id, *price_parts, style=""):
    link = f"{BASE}/itm/{item_id}?trk=abc"
    spans = "".join(f'<span class="su-styled-text s-card__price">{part}</span>' for part in price_parts)
    return (f'<li class="s-card s-card--vertical" style="{style}">'
            f'<a class="s-card__link image-treatment" href="{link}">img</a>'
            f'<a class="s-card__link" href="{link}">Item {item_id}</a>{spans}</li>')


# the newer layout: s-card classes, a hidden 'Shop on eBay' placeholder card and a split price range
def test_reads_new_card_layout(results_page):
    cards = [_new_card(123456, "$20.00", style="display:none"),  # placeholder, not a real item
             _new_card(1, "ILS 50.00"),
             _new_card(2, "ILS 100.00", " to ", "ILS 300.00"),  # top of the range is too expensive
             _new_card(3, "ILS 200.00")]
    results_page.page.set_content(_page(cards))  # replace the current page with these cards
    assert ids(results_page.collect_links_under(max_price=220, limit=5)) == ["1", "3"]
