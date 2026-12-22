"""Detect the South African retailer from cleaned receipt OCR lines."""

from __future__ import annotations

KNOWN_STORES: dict[str, tuple[str, ...]] = {
    "Shoprite": ("shoprite",),
    "Checkers": ("checkers", "sixty60"),
    "Pick n Pay": ("pick n pay", "pnp", "picknpay"),
    "Spar": ("spar", "superspar"),
    "Woolworths": ("woolworths", "woolies"),
    "Boxer": ("boxer",),
}


def detect_store(lines: list[str]) -> str | None:
    """Return the canonical store name if recognised in receipt header lines."""
    haystack = " ".join(lines[:8]).lower()
    for store, keywords in KNOWN_STORES.items():
        if any(keyword in haystack for keyword in keywords):
            return store
    return None
