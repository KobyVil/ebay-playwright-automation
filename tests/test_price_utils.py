# Unit tests for the price parsing helpers in utils/price.py (no browser).
from utils.price import highest_price, parse_prices, shipping_cost


# for a price range we expect the higher value
def test_range_uses_upper_bound():
    assert highest_price("ILS 82.96 to ILS 89.60") == 89.60


# '1,234.50' is one number, not two
def test_thousands_separator():
    assert parse_prices("US $1,234.50") == [1234.50]


# text without digits gives None
def test_no_price():
    assert highest_price("Free") is None


# shipping cost: free, plain amount and converted ('approx') amount
def test_shipping_free():  # 'Free' -> 0
    assert shipping_cost("Free Standard Shipping. See details") == 0.0


def test_shipping_ils():  # plain amount in ILS
    assert shipping_cost("ILS 45.12 eBay International Shipping. See details") == 45.12


def test_shipping_approx():  # the ILS amount after 'approx' wins over the US $ one
    assert shipping_cost("US $15.00 (approx ILS 54.00) eBay International Shipping") == 54.00


# numbers in delivery dates must not be read as money
def test_shipping_ignores_delivery_dates():
    assert shipping_cost("Free 2-4 day delivery | Delivery: Estimated between Thu, Jan 2 and Fri, Jan 10") == 0.0


def test_shipping_thousands_separator():  # '1,050.00' is one number
    assert shipping_cost("ILS 1,050.00 Expedited Shipping") == 1050.00


# no shipping text counts as free
def test_no_shipping_row():
    assert shipping_cost("") == 0.0
