# All URLs and element locators in one place: if eBay changes its HTML, fix it here.
# --- eBay URLs -------------------------------------------------------------
BASE_URL = "https://www.ebay.com"  # the eBay site
CART_URL = "https://cart.ebay.com"  # the shopping cart
FAKE_URL = "https://fake.test"  # used by the offline tests only

# --- paths (appended to BASE_URL) -----------------------------------------
HOME_PATH = "/"  # home page
LOGIN_PATH = "/signin/"  # sign-in page
ITEM_PATH_MARKER = "/itm/"  # every item page URL contains this

# --- eBay "checking your browser" interstitial ----------------------------
CHALLENGE_URL_MARKER = "splashui/challenge"  # appears in the URL of the check page
CHALLENGE_TITLE = "Pardon Our Interruption"  # title of the check page


#-------cart_page locators--------------------------
SUBTOTAL_LABEL_LOC = "//span[normalize-space(text())='Subtotal']"  # 'Subtotal' text in the cart
# 'Remove' button or link of a cart item
REMOVE_BTN_LOC = "xpath=//button[normalize-space(.)='Remove'] | //a[normalize-space(.)='Remove']"


#-------home_page locators--------------------------
# '#name' finds an element by its id
SEARCH_BOX_LOC = "#gh-ac"
# search button
SEARCH_BTN_LOC = "#gh-search-btn"

#-------item_page locators--------------------------
# <select> dropdowns in the item options area
NATIVE_SELECTS_LOC = "//div[contains(@class,'x-msku') or @data-testid='x-msku-evo']//select"
# custom dropdown buttons in the item options area
LISTBOX_BUTTONS_LOC = "//div[contains(@class,'x-msku') or @data-testid='x-msku-evo']//button[contains(@class,'listbox-button__control')]"
# dropdown options that are not disabled
LISTBOX_OPTIONS_LOC = "//*[@role='option' and not(@aria-disabled='true') and not(contains(@class,'disabled'))]"
# 'Add to cart' button, two possible layouts
ADD_TO_CART_LOC = "//*[@id='atcBtn_btn_1' or @data-testid='x-atc-action']//*[self::a or self::button][1] | //a[@id='atcBtn_btn_1']"
TITLE_LOC = "//h1[contains(@class,'x-item-title')]//span"  # item title
# main price
ITEM_PRICE_LOC = "//div[@data-testid='x-price-primary' or contains(@class,'x-price-primary')]//span[contains(@class,'ux-textspans')]"
# converted price
ITEM_PRICE_APPROX_LOC = "//div[@data-testid='x-price-approx' or contains(@class,'x-price-approx')]//span[contains(@class,'ux-textspans')]"
# value part of the shipping row
SHIPPING_LOC = ("//div[@data-testid='ux-labels-values--shipping' or contains(@class,'ux-labels-values--shipping')]"
                "//div[contains(@class,'ux-labels-values__values')]")

#------login_page locators--------------------------
# username field
USER_LOC = "#userid"
# 'Continue' button
CONTINUE_LOC = "#signin-continue-btn"
# password field
PASSWORD_LOC = "#pass"
# 'Sign in' button
SUBMIT_LOC= "#sgnBt"
# greeting in the page header
GREETING_LOC = "#gh-ug" 

# --- search_results_page XPath locators -----------
# every item in the results list
# eBay serves two layouts: 's-card' (newer) and 's-item-card' (older), so each locator covers both
CARDS_LOC = ("//ul[contains(@class,'srp-results')]/li[contains(@class,'s-item-card')"
             " or contains(concat(' ',@class,' '),' s-card ')]")  # every item in the results list
CARD_PRICE_LOC = ".//span[contains(@class,'su-item-card__price') or contains(@class,'s-card__price')]"  # './/' means: inside one card
CARD_LINK_LOC = (".//a[contains(@class,'su-item-card__title')"
                 " or (contains(@class,'s-card__link') and not(contains(@class,'image-treatment')))]")  # link to the item
PLACEHOLDER_ITEM_PATH = "/itm/123456"  # fake 'Shop on eBay' cards point here
NEXT_PAGE_LOC = "//a[contains(@class,'pagination__next') and @href]"  # 'Next' link that has an address
# 'maximum price' input in the filters
MAX_PRICE_INPUT_LOC = ("//input[contains(@aria-label,'Maximum') or contains(@aria-label,'maximum')]"
                    "[ancestor::*[contains(@class,'price') or contains(@class,'x-refine')]]")

