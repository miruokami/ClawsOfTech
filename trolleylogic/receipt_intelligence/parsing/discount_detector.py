"""Identify discount/savings lines on a South African till slip."""

from __future__ import annotations

import re

_DISCOUNT_KEYWORDS = ("discount", "saving", "savings", "promo", "special", "smart shopper", "xtra savings")
_NEG_AMOUNT_RE = re.compile(r"-?\s*R?\s*(\d+(?:\.\d{2}))\s*-?$")


def is_discount_line(line: str) -> bool:
    """Return True if a receipt line looks like a discount or loyalty saving."""
    lower = line.lower()
    return any(keyword in lower for keyword in _DISCOUNT_KEYWORDS)


def extract_discounts(lines: list[str]) -> list[dict[str, object]]:
    """Extract recognised discount descriptions and positive saving amounts."""
    discounts: list[dict[str, object]] = []
    for line in lines:
        if not is_discount_line(line):
            continue
        match = _NEG_AMOUNT_RE.search(line)
        if not match:
            continue
        discounts.append({"line": line, "amount": float(match.group(1))})
    return discounts
