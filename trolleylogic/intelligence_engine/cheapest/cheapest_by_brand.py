"""Find the cheapest listing for a specific brand and product query."""

from __future__ import annotations

from typing import Any


def find_cheapest_by_brand(
    brand: str,
    query: str,
    products: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Return the lowest-priced product matching ``brand`` and ``query``."""
    brand_lc = brand.lower().strip()
    tokens = query.lower().split()
    matches = [
        p
        for p in products
        if p.get("price") is not None
        and str(p.get("brand", "")).lower().strip() == brand_lc
        and all(token in str(p.get("name", "")).lower() for token in tokens)
    ]
    if not matches:
        return None
    return min(matches, key=lambda p: float(p["price"]))
