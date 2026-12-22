"""Compute value-per-nutrient metrics (e.g. grams of protein per Rand)."""

from __future__ import annotations


def nutrient_per_rand(nutrient_grams: float, price: float) -> float:
    """Return grams of a nutrient obtained per R1 spent."""
    if price <= 0:
        raise ValueError("price must be greater than zero.")
    return round(nutrient_grams / price, 3)
