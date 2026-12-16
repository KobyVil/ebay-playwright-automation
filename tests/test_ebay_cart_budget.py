import allure
import pytest


@pytest.mark.e2e
@pytest.mark.usefixtures("clear_cart_before", "clear_cart_after")
@allure.feature("eBay cart")
def test_items_under_price_fit_cart_budget(flow, scenario):
    allure.dynamic.title(f"{scenario['query']} <= {scenario['max_price']}")

    urls = flow.search_items_by_name_under_price(scenario["query"], scenario["max_price"], scenario["limit"])
    assert len(urls) <= scenario["limit"]
    if not urls:
        pytest.skip("no items found")

    added = flow.add_items_to_cart(urls)
    if not added:
        pytest.skip("no item fits max price with shipping")
    flow.assert_cart_total_not_exceeds(scenario["budget_per_item"], len(added))
