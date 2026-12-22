"""Text normalisation helpers shared across scrapers."""

from __future__ import annotations

import re

_WHITESPACE_RE = re.compile(r"\s+")
_PRICE_RE = re.compile(r"R\s*(\d+(?:[\s,]\d{3})*(?:\.\d{1,2})?)", re.IGNORECASE)


def clean_whitespace(text: str) -> str:
    """Collapse repeated whitespace and strip leading/trailing spaces."""
    return _WHITESPACE_RE.sub(" ", text).strip()


def normalise_product_name(name: str) -> str:
    """Normalise a raw retailer product title for comparison and matching."""
    cleaned = clean_whitespace(name)
    cleaned = cleaned.replace("\u00a0", " ")
    return cleaned.strip(" -–|,")


def parse_zar_price(text: str) -> float | None:
    """Extract a South African Rand (ZAR) price from text, or return None."""
    match = _PRICE_RE.search(text)
    if not match:
        return None
    numeric = match.group(1).replace(" ", "").replace(",", "")
    try:
        return round(float(numeric), 2)
    except ValueError:
        return None
