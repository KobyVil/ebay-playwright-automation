from utils.price import highest_price, parse_prices, shipping_cost


def test_range_uses_upper_bound():
    assert highest_price("ILS 82.96 to ILS 89.60") == 89.60


def test_thousands_separator():
    assert parse_prices("US $1,234.50") == [1234.50]


def test_no_price():
    assert highest_price("Free") is None


def test_shipping_free():
    assert shipping_cost("Free Standard Shipping. See details") == 0.0


def test_shipping_ils():
    assert shipping_cost("ILS 45.12 eBay International Shipping. See details") == 45.12


def test_shipping_approx():
    assert shipping_cost("US $15.00 (approx ILS 54.00) eBay International Shipping") == 54.00


def test_shipping_ignores_delivery_dates():
    assert shipping_cost("Free 2-4 day delivery | Delivery: Estimated between Thu, Jan 2 and Fri, Jan 10") == 0.0


def test_shipping_thousands_separator():
    assert shipping_cost("ILS 1,050.00 Expedited Shipping") == 1050.00


def test_no_shipping_row():
    assert shipping_cost("") == 0.0
