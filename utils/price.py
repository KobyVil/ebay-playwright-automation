# Turns price and shipping text from eBay into numbers.
from __future__ import annotations

import re
from typing import List, Optional

# a number with optional thousands separators and decimals, e.g. 1,234.50
_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def parse_prices(text: str) -> List[float]:
    # 'ILS 82.96 to ILS 89.60' -> [82.96, 89.6]
    # find all numbers, remove the commas, convert to float
    return [float(m.replace(",", "")) for m in _NUM.findall(text or "")]


def highest_price(text: str) -> Optional[float]:
    # for a price range take the top value
    values = parse_prices(text)  # all numbers in the text
    return max(values) if values else None  # the biggest one, or None if there are none


# only amounts with cents, so dates like 'Jan 10' are ignored
_MONEY = re.compile(r"\d[\d,]*\.\d{2}\b")
# amount after 'approx', i.e. the price converted to local currency
_APPROX_MONEY = re.compile(r"approx\.?\D*?(\d[\d,]*\.\d{2})\b", re.IGNORECASE)
# the word 'free'
_FREE = re.compile(r"\bfree\b", re.IGNORECASE)


# Order: converted 'approx' amount, else the first amount with cents.
# No amount, or 'free' written before it, means 0.
def shipping_cost(text: str) -> float:
    # 'US $15.00 (approx ILS 54.00)' -> 54.0, 'Free shipping' -> 0.0
    text = text or ""  # None becomes an empty string
    approx = _APPROX_MONEY.search(text)  # look for a converted amount first
    print(f'approx: {approx}')
    if approx:  # found one: use it
        return float(approx.group(1).replace(",", ""))
    money = _MONEY.search(text)  # first amount with cents
    free = _FREE.search(text)  # first 'free'
    # no amount, or 'free' comes before it
    if money is None or (free is not None and free.start() < money.start()):
        return 0.0
    return float(money.group().replace(",", ""))  # the first amount is the shipping cost
