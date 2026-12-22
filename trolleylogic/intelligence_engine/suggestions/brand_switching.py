"""Compare a selected brand against cheaper equivalent alternatives."""

from __future__ import annotations

from typing import Any

from intelligence_engine.cheapest.cheapest_any_brand import _expand_store_offers, _format_rand
from intelligence_engine.cheapest.unit_price_calculator import (
    compute_effective_price,
    compute_unit_price_info,
)
from scrapers.utils.unit_normaliser import normalise_size_label


def find_cheaper_brand_alternative(
    current_item: dict[str, Any],
    candidates: list[dict[str, Any]],
    min_savings: float = 0.0,
    allow_different_size: bool = False,
) -> dict[str, Any] | None:
    """Suggest the best cheaper alternative in the same category.

    - By default (``allow_different_size=False``), compares identical pack sizes
      using effective price (respecting active ``promo_price`` deals).
    - When ``allow_different_size=True``, also considers different pack sizes
      with the same base unit (e.g. ``kg`` or ``L``) ranked by unit price.
    """
    current_price = compute_effective_price(current_item)
    if current_price is None:
        return None

    target_category = current_item.get("category")
    current_size = current_item.get("size") or normalise_size_label(str(current_item.get("name", "")))
    current_brand = str(current_item.get("brand", "")).lower().strip()
    current_unit_info = compute_unit_price_info(current_item)
    qty = float(current_item.get("quantity", 1) or 1)

    same_size_options: list[tuple[float, dict[str, Any]]] = []
    unit_price_options: list[tuple[float, float, dict[str, Any]]] = []

    for offer in _expand_store_offers(candidates):
        if target_category is not None and offer.get("category") != target_category:
            continue
        offer_brand = str(offer.get("brand", "")).lower().strip()
        if offer_brand == current_brand:
            continue
        offer_price = compute_effective_price(offer)
        if offer_price is None:
            continue

        offer_size = offer.get("size") or normalise_size_label(str(offer.get("name", "")))
        sizes_match = (
            current_size is not None
            and offer_size is not None
            and str(offer_size).lower() == str(current_size).lower()
        )

        if sizes_match:
            savings = round(current_price - offer_price, 2)
            if savings > 0 and savings >= min_savings:
                same_size_options.append((offer_price, offer))
        elif allow_different_size and current_unit_info is not None:
            offer_unit_info = compute_unit_price_info(offer)
            if (
                offer_unit_info is not None
                and offer_unit_info["base_unit"] == current_unit_info["base_unit"]
                and offer_unit_info["unit_price"] < current_unit_info["unit_price"]
            ):
                unit_diff = round(current_unit_info["unit_price"] - offer_unit_info["unit_price"], 2)
                equiv_savings = round(
                    (unit_diff / (1000.0 if current_unit_info["base_unit"] in {"g", "ml"} else 1.0))
                    * current_unit_info["base_quantity"],
                    2,
                )
                if equiv_savings >= min_savings:
                    unit_price_options.append((offer_unit_info["unit_price"], equiv_savings, offer))

    if same_size_options:
        best_price, cheapest = min(same_size_options, key=lambda pair: pair[0])
        savings = round(current_price - best_price, 2)
        total_savings = round(savings * qty, 2)
        savings_pct = round((savings / current_price) * 100.0, 2)
        from_brand = current_item.get("brand") or current_item.get("name")
        to_brand = cheapest.get("brand") or cheapest.get("name")
        store = cheapest.get("store")
        message = f"Switch {from_brand} → {to_brand} and save {_format_rand(total_savings)}."
        return {
            "from_brand": current_item.get("brand"),
            "to_brand": cheapest.get("brand"),
            "from_store": current_item.get("store"),
            "store": store,
            "current_price": current_price,
            "new_price": best_price,
            "quantity": qty,
            "savings": savings,
            "total_savings": total_savings,
            "savings_pct": savings_pct,
            "comparison_basis": "pack_price",
            "message": message,
            "recommended_item": cheapest,
        }

    if unit_price_options:
        best_unit_price, equiv_savings, best_offer = min(unit_price_options, key=lambda item: item[0])
        offer_unit_info = compute_unit_price_info(best_offer)
        total_savings = round(equiv_savings * qty, 2)
        from_brand = current_item.get("brand") or current_item.get("name")
        to_brand = best_offer.get("brand") or best_offer.get("name")
        unit_label = offer_unit_info["unit_label"] if offer_unit_info else ""
        message = (
            f"Switch {from_brand} → {to_brand} ({best_offer.get('size')}) at "
            f"{_format_rand(best_unit_price)}/{unit_label.split('/', 1)[-1]} "
            f"and save ~{_format_rand(total_savings)} per equivalent pack."
        )
        return {
            "from_brand": current_item.get("brand"),
            "to_brand": best_offer.get("brand"),
            "from_store": current_item.get("store"),
            "store": best_offer.get("store"),
            "current_price": current_price,
            "new_price": compute_effective_price(best_offer),
            "quantity": qty,
            "savings": equiv_savings,
            "total_savings": total_savings,
            "savings_pct": round((equiv_savings / current_price) * 100.0, 2),
            "comparison_basis": "unit_price",
            "unit_price": best_unit_price,
            "unit_label": unit_label,
            "message": message,
            "recommended_item": best_offer,
        }

    return None
