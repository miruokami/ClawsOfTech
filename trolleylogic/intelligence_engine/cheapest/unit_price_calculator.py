"""Unit price and promo-aware effective price calculations (e.g. R/kg, R/L, R/unit)."""

from __future__ import annotations

from typing import Any

from scrapers.utils.unit_normaliser import parse_unit

_DISPLAY_UNIT_LABEL = {
    "g": ("kg", 1000.0),
    "ml": ("L", 1000.0),
    "unit": ("unit", 1.0),
}


def calculate_unit_price(price: float, quantity: float, per: float = 1000.0) -> float:
    """Return cost normalised to ``per`` base units (e.g. ``per=1000`` for R/kg or R/L)."""
    if quantity <= 0:
        raise ValueError("quantity must be greater than zero.")
    return round((price / quantity) * per, 2)


def compute_effective_price(product: dict[str, Any]) -> float | None:
    """Return the lowest active price (``promo_price`` if valid and lower than ``price``)."""
    regular = product.get("price")
    promo = product.get("promo_price")
    candidates: list[float] = []
    if regular is not None and float(regular) > 0:
        candidates.append(float(regular))
    if promo is not None and float(promo) > 0:
        candidates.append(float(promo))
    if not candidates:
        return None
    return round(min(candidates), 2)


def compute_unit_price_info(product: dict[str, Any]) -> dict[str, Any] | None:
    """Parse pack size and return unit-price metadata for a product record."""
    effective_price = compute_effective_price(product)
    if effective_price is None:
        return None

    size_text = str(product.get("size") or product.get("name") or "")
    parsed = parse_unit(size_text)
    if parsed is None:
        parsed = parse_unit(str(product.get("name") or ""))
    if parsed is None:
        return None

    base_qty, base_unit = parsed
    display_unit, per_factor = _DISPLAY_UNIT_LABEL.get(base_unit, (base_unit, 1.0))
    unit_price = calculate_unit_price(effective_price, base_qty, per=per_factor)
    return {
        "effective_price": effective_price,
        "base_quantity": base_qty,
        "base_unit": base_unit,
        "unit_price": unit_price,
        "unit_label": f"R/{display_unit}",
    }


def enrich_with_unit_prices(products: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return copies of ``products`` annotated with ``effective_price`` and unit-price fields."""
    enriched: list[dict[str, Any]] = []
    for product in products:
        copy_item = dict(product)
        effective = compute_effective_price(product)
        copy_item["effective_price"] = effective
        info = compute_unit_price_info(product)
        if info is not None:
            copy_item["base_quantity"] = info["base_quantity"]
            copy_item["base_unit"] = info["base_unit"]
            copy_item["unit_price"] = info["unit_price"]
            copy_item["unit_label"] = info["unit_label"]
        enriched.append(copy_item)
    return enriched


def rank_by_unit_price(
    products: list[dict[str, Any]],
    base_unit: str | None = None,
) -> list[dict[str, Any]]:
    """Return products with valid unit prices ranked lowest-cost-per-unit first."""
    enriched = [
        item
        for item in enrich_with_unit_prices(products)
        if item.get("unit_price") is not None
        and (base_unit is None or item.get("base_unit") == base_unit)
    ]
    return sorted(enriched, key=lambda item: (float(item["unit_price"]), float(item["effective_price"])))
