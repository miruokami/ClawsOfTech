"""Lookup helper for nutritional metadata linked to catalogue products."""

from __future__ import annotations

from typing import Any


def lookup_nutrition(product_name: str, nutrition_index: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    """Look up nutritional info by case-insensitive product name.

    TODO: Connect to verified SA food composition data / Open Food Facts index.
    """
    return nutrition_index.get(product_name.lower().strip())
