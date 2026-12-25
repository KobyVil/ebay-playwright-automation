# The end-to-end test (runs against the real eBay).
# Runs once per scenario in data/search_scenarios.yaml.
import allure
import pytest


# Search -> add to cart -> check the cart total is within budget.
# The cart is emptied before and after.
@pytest.mark.e2e  # tag, so we can run only these tests with: pytest -m e2e
@pytest.mark.usefixtures("clear_cart_before", "clear_cart_after")  # run the cart cleanup fixtures
@allure.feature("eBay cart")  # group name in the Allure report
def test_items_under_price_fit_cart_budget(flow, scenario):
    allure.dynamic.title(f"{scenario['query']} <= {scenario['max_price']}")  # test name in the Allure report

    # step 1: find items under the max price
    urls = flow.search_items_by_name_under_price(scenario["query"], scenario["max_price"], scenario["limit"])
    assert len(urls) <= scenario["limit"]  # we never get more items than we asked for
    if not urls:  # nothing found?
        pytest.skip("no items found")  # skip the test: there is nothing to check

    # step 2: add them (items too expensive with shipping are replaced)
    added = flow.add_items_to_cart(urls)
    if not added:  # nothing was added?
        pytest.skip("no item fits max price with shipping")
    # step 3: the budget is per item, so it scales with how many were added
    flow.assert_cart_total_not_exceeds(scenario["budget_per_item"], len(added))
