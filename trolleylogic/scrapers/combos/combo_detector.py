"""Detect multi-buy and bundle combo deals (e.g. '2 for R50', 'Combo')."""

from __future__ import annotations

import re

_COMBO_PATTERNS = [
    re.compile(r"\b(\d+)\s+for\s+R\s*(\d+(?:\.\d{1,2})?)\b", re.IGNORECASE),
    re.compile(r"\bcombo\b", re.IGNORECASE),
    re.compile(r"\bbuy\s+(\d+)\s+get\s+(\d+)\b", re.IGNORECASE),
]


def is_combo_deal(text: str) -> bool:
    """Return True if a product or promo description looks like a combo/multi-buy."""
    return any(pattern.search(text) for pattern in _COMBO_PATTERNS)


def detect_combos(items: list[dict]) -> list[dict]:
    """Filter a list of scraped items to those representing combo or multi-buy deals."""
    return [item for item in items if is_combo_deal(str(item.get("name", "")))]
