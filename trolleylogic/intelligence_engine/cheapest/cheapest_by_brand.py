"""Find the cheapest listing for a specific brand and product query (WhatsApp Flow 2)."""

from __future__ import annotations

import re
from typing import Any

from intelligence_engine.cheapest.cheapest_any_brand import (
    _filter_and_sort_offers,
    _format_rand,
)


def _brand_matches(brand: str, product: dict[str, Any]) -> bool:
    brand_lc = brand.lower().strip()
    prod_brand = str(product.get("brand") or "").lower().strip()
    if prod_brand:
        return prod_brand == brand_lc
    prod_name = str(product.get("name") or "").lower()
    return bool(re.search(rf"\b{re.escape(brand_lc)}\b", prod_name))


def detect_brand_in_query(query: str, products: list[dict[str, Any]]) -> tuple[str, str] | None:
    """Detect a known brand inside a free-text query and return ``(brand, remaining_query)``."""
    brands: dict[str, str] = {}
    for product in products:
        raw_brand = str(product.get("brand") or "").strip()
        if raw_brand:
            brands[raw_brand.lower()] = raw_brand

    # Prefer longer multi-word brand names first.
    for brand_lc in sorted(brands, key=len, reverse=True):
        pattern = re.compile(rf"\b{re.escape(brand_lc)}\b", re.IGNORECASE)
        if pattern.search(query):
            remaining = re.sub(r"\s+", " ", pattern.sub("", query)).strip()
            if remaining:
                return (brands[brand_lc], remaining)
    return None


def find_cheapest_by_brand(
    brand: str,
    query: str,
    products: list[dict[str, Any]],
    allowed_stores: set[str] | list[str] | None = None,
    by_unit_price: bool = False,
) -> dict[str, Any] | None:
    """Return the lowest-priced offer matching ``brand`` and ``query``."""
    brand_products = [p for p in products if _brand_matches(brand, p)]
    if not brand_products:
        return None
    matches = _filter_and_sort_offers(
        query,
        brand_products,
        allowed_stores=allowed_stores,
        by_unit_price=by_unit_price,
    )
    return matches[0] if matches else None


def format_cheapest_by_brand_reply(brand: str, query: str, result: dict[str, Any] | None) -> str:
    """Format a concise WhatsApp Flow 2 reply."""
    if result is None:
        return f"No matching prices found for {brand} {query} today."
    price = result.get("effective_price", result.get("price"))
    store = result.get("store") or "a tracked store"
    reply = f"Cheapest {brand} {query}: {_format_rand(float(price))} at {store}."
    if result.get("is_promo"):
        reply += " (on promo)"
    return reply
