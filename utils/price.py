from __future__ import annotations

import re
from typing import List, Optional

_NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def parse_prices(text: str) -> List[float]:
    # 'ILS 82.96 to ILS 89.60' -> [82.96, 89.6]
    return [float(m.replace(",", "")) for m in _NUM.findall(text or "")]


def highest_price(text: str) -> Optional[float]:
    # for a price range take the top value
    values = parse_prices(text)
    return max(values) if values else None


# only amounts with cents, so dates like 'Jan 10' are ignored
_MONEY = re.compile(r"\d[\d,]*\.\d{2}\b")
_APPROX_MONEY = re.compile(r"approx\.?\D*?(\d[\d,]*\.\d{2})\b", re.IGNORECASE)
_FREE = re.compile(r"\bfree\b", re.IGNORECASE)


def shipping_cost(text: str) -> float:
    # 'US $15.00 (approx ILS 54.00)' -> 54.0, 'Free shipping' -> 0.0
    text = text or ""
    approx = _APPROX_MONEY.search(text)
    if approx:
        return float(approx.group(1).replace(",", ""))
    money = _MONEY.search(text)
    free = _FREE.search(text)
    if money is None or (free is not None and free.start() < money.start()):
        return 0.0
    return float(money.group().replace(",", ""))
