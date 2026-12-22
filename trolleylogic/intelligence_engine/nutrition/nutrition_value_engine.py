"""Compute value-per-nutrient metrics (e.g. grams of protein per Rand)."""

from __future__ import annotations

from typing import Any

from intelligence_engine.cheapest.unit_price_calculator import compute_effective_price
from intelligence_engine.nutrition.nutrition_lookup import lookup_nutrition


def nutrient_per_rand(nutrient_grams: float, price: float) -> float:
    """Return grams of a nutrient obtained per R1 spent."""
    if price <= 0:
        raise ValueError("price must be greater than zero.")
    return round(nutrient_grams / price, 3)


def rank_by_nutrient_value(
    products: list[dict[str, Any]],
    nutrition_index: dict[str, dict[str, Any]],
    nutrient: str = "protein_g",
) -> list[dict[str, Any]]:
    """Rank products highest nutrient-grams-per-Rand first."""
    ranked: list[dict[str, Any]] = []
    for product in products:
        price = compute_effective_price(product)
        if price is None:
            continue
        entry = lookup_nutrition(str(product.get("name", "")), nutrition_index)
        if not entry or entry.get(nutrient) is None:
            continue
        value = nutrient_per_rand(float(entry[nutrient]), price)
        enriched = dict(product)
        enriched["effective_price"] = price
        enriched["nutrient"] = nutrient
        enriched["nutrient_value"] = float(entry[nutrient])
        enriched["nutrient_per_rand"] = value
        ranked.append(enriched)
    ranked.sort(key=lambda item: float(item["nutrient_per_rand"]), reverse=True)
    return ranked
