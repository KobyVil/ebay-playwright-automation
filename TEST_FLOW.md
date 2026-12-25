# Flow of `test_items_under_price_fit_cart_budget`

Test file: [tests/test_ebay_cart_budget.py](tests/test_ebay_cart_budget.py)

Example scenario: `shoes`, max price 220, 5 items, budget 220 per item.

The cart is cleared **before** the browser closes, because clearing it needs an open browser.

## 1. Setup (before the test body)

1. **`settings`** reads `config/settings.yaml`, once per run.
2. **`flow`** builds the browser and the `ShoppingFlow`:
   - builds the artifacts folder path, `artifacts/shoes_under_220`
   - starts Playwright and launches a browser (or connects to your Chrome if a CDP URL is set)
   - starts trace recording and opens a tab
   - creates `ShoppingFlow(...)`, which stores the tab, a random generator with seed 42 and an empty set of tried URLs
   - hands it over with `yield` and pauses there until the test ends
3. **`credentials`** reads `EBAY_USER` and `EBAY_PASS`.
4. **`clear_cart_before`** logs in (or stays a guest if there are no credentials), then empties the cart.
5. **`clear_cart_after`** reaches its `yield` and waits.
6. **`scenario`** supplies the values from `data/search_scenarios.yaml`.

## 2. Test body

### Step 1: search (`search_items_by_name_under_price`)

1. Open the eBay home page and wait out the "checking your browser" page if it appears.
2. Close popups, type `shoes` and press Enter.
3. Apply the max price filter, through the input box or else through `_udhi` in the URL.
4. Go through the result cards, skipping ads, duplicates and items over 220.
5. Move to the next page until there are 5 links or no pages left.
6. Remember the URLs.

**Checks:** no more than 5 URLs. If there are none, the test is **skipped**.

### Step 2: add to cart (`add_items_to_cart`)

For each URL:

1. Open the item in a new tab.
2. Pick random options (size, color).
3. Read the price and shipping.
4. If the total is over 220 or the price can't be read, take a screenshot and skip the item.
5. Otherwise click **Add to cart**, wait for confirmation and take a screenshot.
6. Close the tab.

Skipped items are replaced from the search results. It stops searching for replacements after 10 or more skips, or when nothing new is found.

**Check:** if nothing was added, the test is **skipped**.

### Step 3: last assertion (`assert_cart_total_not_exceeds`)

1. Open the cart and read **Subtotal**.
2. Calculate the limit: `220 x number of items added` (1100 for 5 items).
3. Take a screenshot and attach both numbers to Allure.
4. `assert total <= threshold`

## 3. Teardown (runs on pass, fail or skip)

1. **`clear_cart_after`** removes items one by one until no **Remove** button is left. An error here is only logged, so it doesn't change the test result.
2. **`flow`** resumes after its `yield`:
   - saves `trace.zip`
   - closes the context (not if it is your own Chrome)
   - calls `browser.close()`
   - leaves the `with` block, which stops Playwright

`ShoppingFlow` has no close method of its own. It goes away when the browser it uses is closed.

## Short version

```
settings -> flow (browser opens) -> credentials -> login + clear cart
    -> search -> add to cart -> check subtotal
-> clear cart -> save trace -> close browser
```
