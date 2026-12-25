# price + shipping check with fake pages (no ebay)
import pytest
from playwright.sync_api import sync_playwright

from flows.shopping_flow import ShoppingFlow
from pages.search_results_page import SearchResultsPage

from utils.constants import FAKE_URL

BASE = FAKE_URL  # fake website address; nothing is really sent there


# HTML of one search result card
def _card(item_id, price):
    return (f'<li class="su-item-card s-item-card"><a class="su-item-card__title" '
            f'href="{BASE}/itm/{item_id}">Item {item_id}</a>'
            f'<span class="su-item-card__price">{price}</span></li>')


# HTML of one results page, with a 'Next' link if next_page is given
def _results(cards, next_page=None):
    # the 'Next' link, or nothing on the last page
    nxt = f'<a class="pagination__next" href="{BASE}/sch/{next_page}">Next</a>' if next_page else ""
    return f'<html><body><ul class="srp-results">{"".join(cards)}</ul>{nxt}</body></html>'


# HTML of one item page; shipping=None means no shipping row at all
def _item(item_id, price, shipping):
    shipping_row = (
        '<div class="ux-labels-values ux-labels-values--shipping" data-testid="ux-labels-values--shipping">'
        '<div class="ux-labels-values__labels">Shipping:</div>'
        f'<div class="ux-labels-values__values"><span>{shipping}</span></div></div>'
    ) if shipping is not None else ""
    return (
        f'<html><head><title>Item {item_id}</title></head><body>'
        f'<h1 class="x-item-title"><span>Item {item_id}</span></h1>'
        f'<div class="x-price-primary" data-testid="x-price-primary"><span class="ux-textspans">{price}</span></div>'
        f'{shipping_row}'
        '<div data-testid="x-atc-action"><button onclick="document.body.append(\'Added to cart\'); '
        'window.addedToCart = true">Add to cart</button></div>'
        '</body></html>'
    )


# two fake result pages
SEARCH = {
    "p1": _results([_card(1, "ILS 50.00"), _card(2, "ILS 60.00"), _card(3, "ILS 70.00")], "p2"),
    "p2": _results([_card(4, "ILS 80.00"), _card(5, "ILS 90.00")]),
}
# item pages; the comment on each line is price + shipping vs. the max of 100
ITEMS = {
    "1": _item(1, "ILS 50.00", "ILS 20.00 Standard Shipping. See details"),       # 70  ok
    "2": _item(2, "ILS 60.00", "ILS 55.00 Expedited Shipping"),                    # 115 over
    "3": _item(3, "ILS 70.00", "Free Standard Shipping"),                          # 70  ok
    "4": _item(4, "ILS 80.00", "US $10.00 (approx ILS 37.00) eBay International"), # 117 over
    "5": _item(5, "ILS 90.00", None),                                              # 90  ok
}


# a real ShoppingFlow on a headless browser, with all requests faked
@pytest.fixture
def flow(tmp_path):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)  # headless = no browser window
        try:
            context = browser.new_context()  # new browser session
            context.route("**/sch/*", lambda route: route.fulfill(  # fake the search result pages
                content_type="text/html", body=SEARCH[route.request.url.rsplit("/", 1)[1]]))
            context.route("**/itm/*", lambda route: route.fulfill(  # fake the item pages
                content_type="text/html", body=ITEMS[route.request.url.rsplit("/", 1)[1]]))
            page = context.new_page()
            yield ShoppingFlow(context, page, BASE, tmp_path)  # give the flow to the test
        finally:
            browser.close()  # always close the browser


# does what search_items_by_name_under_price does, minus the home page
# and the price filter, which the fake site doesn't have
def _search(flow, max_price, limit):
    flow.page.goto(f"{BASE}/sch/p1")  # open the first results page
    results = SearchResultsPage(flow.page, BASE)
    urls = results.collect_links_under(max_price, limit)  # collect the item links
    flow._results, flow._max_price = results, max_price  # save what the flow needs to find replacements
    flow._tried.update(urls)
    return urls


# shorten URLs to item ids, to keep the asserts readable
def ids(urls):
    return [u.rsplit("/", 1)[1] for u in urls]  # the last part of each URL is the item id


# a too-expensive item is replaced by the next one
def test_item_over_max_with_shipping_is_replaced(flow):
    urls = _search(flow, max_price=100, limit=2)  # ask for 2 items, up to 100 each
    assert ids(urls) == ["1", "2"]
    added = flow.add_items_to_cart(urls)
    # 2 is 60 + 55 shipping
    assert ids(added) == ["1", "3"]
  # 65 is lower than every price + shipping of these items

# replacements can come from page 2 (item 4 is skipped too)
def test_replacement_continues_on_next_results_page(flow):
    urls = _search(flow, max_price=100, limit=3)
    assert ids(urls) == ["1", "2", "3"]
    added = flow.add_items_to_cart(urls)
    assert ids(added) == ["1", "3", "5"]


# nothing fits, so nothing is added and no error is raised
def test_returns_fewer_items_when_no_replacement_fits(flow):
    urls = _search(flow, max_price=65, limit=2)
    assert ids(urls) == ["1", "2"]
    assert flow.add_items_to_cart(urls) == []
