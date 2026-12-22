"""Identify discount and loyalty savings lines on a South African till slip."""

from __future__ import annotations

import re

_DISCOUNT_KEYWORDS = (
    "xtra savings",
    "smart shopper",
    "wrewards",
    "myschool",
    "combo saving",
    "instant saving",
    "promo discount",
    "discount",
    "saving",
    "savings",
    "promo",
    "special",
    "less",
)
_SUMMARY_SAVINGS_RE = re.compile(r"\btotal\s+(?:xtra\s+)?savings?\b|\byou\s+saved\b|\bsaved\s+today\b", re.IGNORECASE)
_AMOUNT_RE = re.compile(r"(?:\(\s*R?\s*(\d+(?:\.\d{2}))\s*\)|[-−]?\s*R?\s*(\d+(?:\.\d{2}))\s*[-−]?)\s*$")


def is_summary_savings_line(line: str) -> bool:
    """Return True if the line prints a receipt-level total savings summary."""
    return bool(_SUMMARY_SAVINGS_RE.search(line))


def is_discount_line(line: str) -> bool:
    """Return True if a receipt line looks like an itemised discount or loyalty saving."""
    if is_summary_savings_line(line):
        return False
    lower = line.lower()
    return any(keyword in lower for keyword in _DISCOUNT_KEYWORDS)


def _extract_positive_amount(line: str) -> float | None:
    match = _AMOUNT_RE.search(line.strip())
    if not match:
        return None
    raw = match.group(1) or match.group(2)
    try:
        value = float(raw)
    except ValueError:
        return None
    return round(value, 2) if value > 0 else None


def extract_discounts(lines: list[str]) -> list[dict[str, object]]:
    """Extract itemised discount descriptions and positive saving amounts."""
    discounts: list[dict[str, object]] = []
    for line in lines:
        if not is_discount_line(line):
            continue
        amount = _extract_positive_amount(line)
        if amount is None:
            continue
        discounts.append({"line": line, "amount": amount})
    return discounts


def extract_reported_total_savings(lines: list[str]) -> float | None:
    """Extract a printed ``TOTAL SAVINGS`` / ``YOU SAVED`` amount if present."""
    for line in lines:
        if is_summary_savings_line(line):
            return _extract_positive_amount(line)
    return None
