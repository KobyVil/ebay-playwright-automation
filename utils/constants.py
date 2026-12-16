# --- eBay URLs -------------------------------------------------------------
BASE_URL = "https://www.ebay.com"
CART_URL = "https://cart.ebay.com"
FAKE_URL = "https://fake.test"

# --- paths (appended to BASE_URL) -----------------------------------------
HOME_PATH = "/"
LOGIN_PATH = "/signin/"
ITEM_PATH_MARKER = "/itm/"

# --- eBay "checking your browser" interstitial ----------------------------
CHALLENGE_URL_MARKER = "splashui/challenge"
CHALLENGE_TITLE = "Pardon Our Interruption"


#-------cart_page locators--------------------------
SUBTOTAL_LABEL_LOC = "//span[normalize-space(text())='Subtotal']"
REMOVE_BTN_LOC = "xpath=//button[normalize-space(.)='Remove'] | //a[normalize-space(.)='Remove']"


#-------home_page locators--------------------------
SEARCH_BOX_LOC = "#gh-ac"
SEARCH_BTN_LOC = "#gh-search-btn"

#-------item_page locators--------------------------
NATIVE_SELECTS_LOC = "//div[contains(@class,'x-msku') or @data-testid='x-msku-evo']//select"
LISTBOX_BUTTONS_LOC = "//div[contains(@class,'x-msku') or @data-testid='x-msku-evo']//button[contains(@class,'listbox-button__control')]"
LISTBOX_OPTIONS_LOC = "//*[@role='option' and not(@aria-disabled='true') and not(contains(@class,'disabled'))]"
ADD_TO_CART_LOC = "//*[@id='atcBtn_btn_1' or @data-testid='x-atc-action']//*[self::a or self::button][1] | //a[@id='atcBtn_btn_1']"
TITLE_LOC = "//h1[contains(@class,'x-item-title')]//span"
ITEM_PRICE_LOC = "//div[@data-testid='x-price-primary' or contains(@class,'x-price-primary')]//span[contains(@class,'ux-textspans')]"
ITEM_PRICE_APPROX_LOC = "//div[@data-testid='x-price-approx' or contains(@class,'x-price-approx')]//span[contains(@class,'ux-textspans')]"
SHIPPING_LOC = ("//div[@data-testid='ux-labels-values--shipping' or contains(@class,'ux-labels-values--shipping')]"
                "//div[contains(@class,'ux-labels-values__values')]")

#------login_page locators--------------------------
USER_LOC = "#userid"
CONTINUE_LOC = "#signin-continue-btn"
PASSWORD_LOC = "#pass"
SUBMIT_LOC= "#sgnBt"
GREETING_LOC = "#gh-ug" 

# --- search_results_page XPath locators -----------
CARDS_LOC = "//ul[contains(@class,'srp-results')]/li[contains(@class,'s-item-card')]"
CARD_PRICE_LOC = ".//span[contains(@class,'su-item-card__price')]"
CARD_LINK_LOC = ".//a[contains(@class,'su-item-card__title')]"
NEXT_PAGE_LOC = "//a[contains(@class,'pagination__next') and @href]"
MAX_PRICE_INPUT_LOC = ("//input[contains(@aria-label,'Maximum') or contains(@aria-label,'maximum')]"
                    "[ancestor::*[contains(@class,'price') or contains(@class,'x-refine')]]")

