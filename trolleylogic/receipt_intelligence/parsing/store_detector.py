"""Detect the South African retailer from cleaned receipt OCR lines."""

from __future__ import annotations

import re

# Note: Shoprite Holdings owns both Shoprite and Checkers, so legal entity text
# such as "SHOPRITE CHECKERS (PTY) LTD" is stripped before matching store banners.
_LEGAL_ENTITY_RE = re.compile(r"shoprite\s+checkers\s*\(?\s*pty\s*\)?\s*ltd\.?", re.IGNORECASE)

KNOWN_STORES: dict[str, tuple[str, ...]] = {
    "Checkers": ("checkers hyper", "checkers", "sixty60"),
    "Usave": ("usave",),
    "Shoprite": ("shoprite",),
    "Pick n Pay": ("pick n pay", "picknpay", "pnp"),
    "Spar": ("superspar", "kwikspar", "spar"),
    "Woolworths": ("woolworths", "woolies"),
    "Boxer": ("boxer",),
    "Makro": ("makro",),
    "Food Lover's Market": ("food lover's market", "food lovers market", "flm"),
}


def detect_store(lines: list[str]) -> str | None:
    """Return the canonical store name if recognised in receipt header lines."""
    header_lines = lines[:8]
    cleaned_header = [_LEGAL_ENTITY_RE.sub(" ", line).strip() for line in header_lines]

    # Prefer matches in the first 3 lines (store banner), ignoring legal entity boilerplate.
    for scope in (cleaned_header[:3], cleaned_header, header_lines):
        haystack = " ".join(scope).lower()
        for store, keywords in KNOWN_STORES.items():
            for keyword in keywords:
                if re.search(rf"\b{re.escape(keyword)}\b", haystack):
                    return store
    return None
