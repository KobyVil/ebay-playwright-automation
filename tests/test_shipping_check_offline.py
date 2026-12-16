# price + shipping check with fake pages (no ebay)
import pytest
from playwright.sync_api import sync_playwright

from flows.shopping_flow import ShoppingFlow
from pages.search_results_page import SearchResultsPage

from utils.constants import FAKE_URL

BASE = FAKE_URL


def _card(item_id, price):
    return (f'<li class="su-item-card s-item-card"><a class="su-item-card__title" '
            f'href="{BASE}/itm/{item_id}">Item {item_id}</a>'
            f'<span class="su-item-card__price">{price}</span></li>')


def _results(cards, next_page=None):
    nxt = f'<a class="pagination__next" href="{BASE}/sch/{next_page}">Next</a>' if next_page else ""
    return f'<html><body><ul class="srp-results">{"".join(cards)}</ul>{nxt}</body></html>'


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


SEARCH = {
    "p1": _results([_card(1, "ILS 50.00"), _card(2, "ILS 60.00"), _card(3, "ILS 70.00")], "p2"),
    "p2": _results([_card(4, "ILS 80.00"), _card(5, "ILS 90.00")]),
}
ITEMS = {
    "1": _item(1, "ILS 50.00", "ILS 20.00 Standard Shipping. See details"),       # 70  ok
    "2": _item(2, "ILS 60.00", "ILS 55.00 Expedited Shipping"),                    # 115 over
    "3": _item(3, "ILS 70.00", "Free Standard Shipping"),                          # 70  ok
    "4": _item(4, "ILS 80.00", "US $10.00 (approx ILS 37.00) eBay International"), # 117 over
    "5": _item(5, "ILS 90.00", None),                                              # 90  ok
}


@pytest.fixture
def flow(tmp_path):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            context = browser.new_context()
            context.route("**/sch/*", lambda route: route.fulfill(
                content_type="text/html", body=SEARCH[route.request.url.rsplit("/", 1)[1]]))
            context.route("**/itm/*", lambda route: route.fulfill(
                content_type="text/html", body=ITEMS[route.request.url.rsplit("/", 1)[1]]))
            page = context.new_page()
            yield ShoppingFlow(context, page, BASE, tmp_path)
        finally:
            browser.close()


def _search(flow, max_price, limit):
    flow.page.goto(f"{BASE}/sch/p1")
    results = SearchResultsPage(flow.page, BASE)
    urls = results.collect_links_under(max_price, limit)
    flow._results, flow._max_price = results, max_price
    flow._tried.update(urls)
    return urls


def ids(urls):
    return [u.rsplit("/", 1)[1] for u in urls]


def test_item_over_max_with_shipping_is_replaced(flow):
    urls = _search(flow, max_price=100, limit=2)
    assert ids(urls) == ["1", "2"]
    added = flow.add_items_to_cart(urls)
    # 2 is 60 + 55 shipping
    assert ids(added) == ["1", "3"]


def test_replacement_continues_on_next_results_page(flow):
    urls = _search(flow, max_price=100, limit=3)
    assert ids(urls) == ["1", "2", "3"]
    added = flow.add_items_to_cart(urls)
    assert ids(added) == ["1", "3", "5"]


def test_returns_fewer_items_when_no_replacement_fits(flow):
    urls = _search(flow, max_price=65, limit=2)
    assert ids(urls) == ["1", "2"]
    assert flow.add_items_to_cart(urls) == []
