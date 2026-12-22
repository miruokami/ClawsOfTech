"""Parse individual purchased items and prices from receipt OCR lines."""

from __future__ import annotations

import re

_ITEM_PRICE_RE = re.compile(r"^(.+?)\s+R?\s*(\d+(?:\.\d{2}))$")
_SKIP_KEYWORDS = ("total", "subtotal", "vat", "change", "cash", "card", "tender", "balance")


def parse_line_items(lines: list[str]) -> list[dict[str, object]]:
    """Extract candidate ``{raw_name, price}`` entries from cleaned receipt lines."""
    items: list[dict[str, object]] = []
    for line in lines:
        lower = line.lower()
        if any(keyword in lower for keyword in _SKIP_KEYWORDS):
            continue
        match = _ITEM_PRICE_RE.match(line)
        if not match:
            continue
        name = match.group(1).strip()
        price = float(match.group(2))
        if name and price > 0:
            items.append({"raw_name": name, "price": price})
    return items
