# eBay e2e – Playwright (Python), POM + OOP + data-driven + Allure

Scenario: search → price-filter → collect ≤ N item URLs → add to cart → assert cart total ≤ budget × count.

```
pages/      Page Objects (BasePage → Home, SearchResults, Item, Cart, Login)
flows/      ShoppingFlow: login, search_items_by_name_under_price, add_items_to_cart, assert_cart_total_not_exceeds
data/       search_scenarios.yaml  (data-driven inputs; one test per entry)
config/     settings.yaml
utils/      price parsing, screenshot/Allure evidence, config loading
tests/      pytest tests + fixtures
```

## Run
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/playwright install chromium
.venv/bin/pytest                      # results -> allure-results/, screenshots + trace.zip -> artifacts/<scenario>/
```
Login is optional: set `EBAY_USER` / `EBAY_PASS` (never committed). Without them the run is a guest session.

## Allure report
`allure-pytest` (in `requirements.txt`) writes raw results to `allure-results/` on every run; each run clears the previous results.
Turning them into a report needs the Allure command-line tool, which is not a pip package and needs Java.

1. Install the Allure CLI once:
   ```bash
   brew install allure                 # macOS; installs Java too
   # other systems: npm install -g allure-commandline   (needs Java 8+)
   allure --version
   ```
2. Run the tests: `.venv/bin/pytest`
3. Open the report, either way:
   ```bash
   # quick look: builds a temporary report and opens it in the browser
   allure serve allure-results

   # or keep the report as files in allure-report/, then open it
   allure generate allure-results -o allure-report --clean
   allure open allure-report
   ```
   Press Ctrl+C in the terminal to stop the report server.

Each test in the report has its screenshots, the collected item URLs and the cart totals attached. Screenshots and the Playwright `trace.zip` are also saved in `artifacts/<scenario>/`.

## Known limitation: eBay bot protection
eBay answers scripted browsers with an "Error Page" (HTTP 403) from some networks, including
Playwright's bundled Chromium here. The framework does not evade this. If you hit it, start a normal Chrome yourself:
```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9222 --user-data-dir=/tmp/ebay-profile
EBAY_CDP_URL=http://localhost:9222 .venv/bin/pytest
```
Prices are in the currency eBay shows for your region (ILS in Israel); set `max_price` accordingly.
