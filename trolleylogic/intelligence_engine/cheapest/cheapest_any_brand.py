"""Find the cheapest matching product across all brands and stores."""

from __future__ import annotations

from typing import Any


def find_cheapest_any_brand(
    query: str,
    products: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Return the lowest-priced product whose name matches all tokens in ``query``."""
    tokens = query.lower().split()
    matches = [
        p
        for p in products
        if p.get("price") is not None
        and all(token in str(p.get("name", "")).lower() for token in tokens)
    ]
    if not matches:
        return None
    return min(matches, key=lambda p: float(p["price"]))
