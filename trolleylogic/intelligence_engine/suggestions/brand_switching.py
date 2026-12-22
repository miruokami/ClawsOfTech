"""Compare a selected brand against cheaper equivalent alternatives."""

from __future__ import annotations

from typing import Any


def find_cheaper_brand_alternative(
    current_item: dict[str, Any],
    candidates: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Suggest the cheapest candidate in the same category/size that costs less."""
    current_price = float(current_item["price"])
    target_category = current_item.get("category")
    target_size = current_item.get("size")
    current_brand = str(current_item.get("brand", "")).lower()

    alternatives = [
        item
        for item in candidates
        if item.get("price") is not None
        and item.get("category") == target_category
        and item.get("size") == target_size
        and str(item.get("brand", "")).lower() != current_brand
        and float(item["price"]) < current_price
    ]
    if not alternatives:
        return None
    cheapest = min(alternatives, key=lambda item: float(item["price"]))
    return {
        "from_brand": current_item.get("brand"),
        "to_brand": cheapest.get("brand"),
        "store": cheapest.get("store"),
        "savings": round(current_price - float(cheapest["price"]), 2),
        "recommended_item": cheapest,
    }
