"""Store comparison and split-store basket optimisation (App User Flows 4, 5, and 6)."""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from typing import Any

from intelligence_engine.cheapest.cheapest_any_brand import (
    _expand_store_offers,
    _format_rand,
)
from intelligence_engine.cheapest.unit_price_calculator import compute_effective_price
from scrapers.utils.unit_normaliser import normalise_size_label


def _item_key(item: dict[str, Any]) -> str:
    return str(item.get("product_id") or item.get("id") or item.get("name") or "")


def _offer_matches_list_item(item: dict[str, Any], offer: dict[str, Any]) -> bool:
    """Match a shopping-list item to a store offer by product ID, or exact name/brand+size."""
    item_pid = item.get("product_id") or item.get("id")
    offer_pid = offer.get("product_id") or offer.get("id")
    if item_pid is not None and offer_pid is not None and str(item_pid) == str(offer_pid):
        return True

    item_name = str(item.get("name") or "").lower().strip()
    offer_name = str(offer.get("name") or "").lower().strip()
    if item_name and offer_name and item_name == offer_name:
        return True

    item_brand = str(item.get("brand") or "").lower().strip()
    offer_brand = str(offer.get("brand") or "").lower().strip()
    item_cat = item.get("category")
    offer_cat = offer.get("category")
    item_size = item.get("size") or normalise_size_label(str(item.get("name") or ""))
    offer_size = offer.get("size") or normalise_size_label(str(offer.get("name") or ""))
    if (
        item_brand
        and item_brand == offer_brand
        and item_cat is not None
        and item_cat == offer_cat
        and item_size is not None
        and offer_size is not None
        and str(item_size).lower() == str(offer_size).lower()
    ):
        return True
    return False


def _build_store_price_matrix(
    shopping_list: list[dict[str, Any]],
    catalogue: list[dict[str, Any]],
    stores: list[str] | None = None,
) -> tuple[list[str], list[dict[str, Any]]]:
    """Return available store names and per-item best offer mapped by store."""
    offers = _expand_store_offers(catalogue)
    allowed_lc = {s.lower() for s in stores} if stores else None

    discovered_stores: dict[str, str] = {}
    for offer in offers:
        store_name = offer.get("store")
        if not store_name:
            continue
        if allowed_lc is not None and str(store_name).lower() not in allowed_lc:
            continue
        discovered_stores[str(store_name).lower()] = str(store_name)

    store_names = list(stores) if stores else sorted(discovered_stores.values())

    matrix: list[dict[str, Any]] = []
    for item in shopping_list:
        qty = float(item.get("quantity", 1) or 1)
        by_store: dict[str, dict[str, Any]] = {}
        for offer in offers:
            store_name = offer.get("store")
            if not store_name:
                continue
            if allowed_lc is not None and str(store_name).lower() not in allowed_lc:
                continue
            if not _offer_matches_list_item(item, offer):
                continue
            effective = compute_effective_price(offer)
            if effective is None:
                continue
            store_key = str(store_name)
            prev = by_store.get(store_key)
            if prev is None or effective < float(prev["unit_price"]):
                by_store[store_key] = {
                    "store": store_key,
                    "unit_price": effective,
                    "line_total": round(effective * qty, 2),
                    "offer": offer,
                }
        matrix.append(
            {
                "item": item,
                "item_key": _item_key(item),
                "quantity": qty,
                "by_store": by_store,
            }
        )
    return store_names, matrix


def compare_stores(
    shopping_list: list[dict[str, Any]],
    catalogue: list[dict[str, Any]],
    stores: list[str] | None = None,
) -> dict[str, Any]:
    """Compare single-store basket totals across retailers (App User Flow 4)."""
    store_names, matrix = _build_store_price_matrix(shopping_list, catalogue, stores=stores)
    results: dict[str, dict[str, Any]] = {}

    for store in store_names:
        total = 0.0
        matched_count = 0
        missing: list[str] = []
        items_detail: list[dict[str, Any]] = []

        for row in matrix:
            entry = row["by_store"].get(store)
            if entry is None:
                missing.append(str(row["item"].get("name") or row["item_key"]))
                continue
            matched_count += 1
            total += float(entry["line_total"])
            items_detail.append(
                {
                    "name": row["item"].get("name") or row["item_key"],
                    "product_id": row["item"].get("product_id") or row["item"].get("id"),
                    "quantity": row["quantity"],
                    "unit_price": entry["unit_price"],
                    "line_total": entry["line_total"],
                }
            )

        results[store] = {
            "store": store,
            "total": round(total, 2),
            "matched_count": matched_count,
            "missing_items": missing,
            "complete_coverage": len(missing) == 0,
            "items": items_detail,
        }

    complete_stores = [r for r in results.values() if r["complete_coverage"] and r["matched_count"] > 0]
    cheapest_complete = min(complete_stores, key=lambda r: r["total"]) if complete_stores else None
    highest_complete = max(complete_stores, key=lambda r: r["total"]) if complete_stores else None
    single_store_savings = (
        round(highest_complete["total"] - cheapest_complete["total"], 2)
        if cheapest_complete and highest_complete
        else 0.0
    )

    return {
        "stores": results,
        "cheapest_complete_store": cheapest_complete["store"] if cheapest_complete else None,
        "cheapest_complete_total": cheapest_complete["total"] if cheapest_complete else None,
        "highest_complete_total": highest_complete["total"] if highest_complete else None,
        "single_store_savings": single_store_savings,
    }


def _evaluate_subset(
    store_subset: tuple[str, ...],
    matrix: list[dict[str, Any]],
) -> tuple[int, float, dict[str, dict[str, Any]], list[str]]:
    """Assign each item to the cheapest store inside ``store_subset``."""
    allowed = set(store_subset)
    assignments: dict[str, dict[str, Any]] = {}
    missing: list[str] = []
    total = 0.0

    for row in matrix:
        candidates = [entry for store, entry in row["by_store"].items() if store in allowed]
        if not candidates:
            missing.append(str(row["item"].get("name") or row["item_key"]))
            continue
        best = min(candidates, key=lambda entry: float(entry["line_total"]))
        assignments[row["item_key"]] = best
        total += float(best["line_total"])

    return len(missing), round(total, 2), assignments, missing


def optimize_split_store(
    shopping_list: list[dict[str, Any]],
    catalogue: list[dict[str, Any]],
    stores: list[str] | None = None,
    max_stores: int | None = None,
    min_split_savings: float = 0.01,
    parent_list_id: str | None = None,
) -> dict[str, Any]:
    """Generate optimal split-store sublists (App User Flows 5 & 6).

    Minimises missing items first, then total basket cost. When ``max_stores``
    is provided, evaluates all store subsets up to that size.
    """
    comparison = compare_stores(shopping_list, catalogue, stores=stores)
    store_names, matrix = _build_store_price_matrix(shopping_list, catalogue, stores=stores)

    if not store_names or not matrix:
        return {
            "recommended_strategy": "single_store",
            "split_total": 0.0,
            "cheapest_single_store": comparison["cheapest_complete_store"],
            "cheapest_single_total": comparison["cheapest_complete_total"],
            "savings_vs_single_store": 0.0,
            "sublists": {},
            "unmatched_items": [],
            "comparison": comparison,
        }

    if max_stores is not None:
        if max_stores <= 0:
            raise ValueError("max_stores must be greater than zero.")
        cap = min(max_stores, len(store_names))
        candidate_subsets: list[tuple[str, ...]] = []
        for size in range(1, cap + 1):
            candidate_subsets.extend(combinations(store_names, size))
        # Minimise missing count, then total cost, then number of stores visited.
        best_missing_cnt, best_total, best_assignments, best_missing = min(
            (_evaluate_subset(subset, matrix) + (len(subset),) for subset in candidate_subsets),
            key=lambda res: (res[0], res[1], res[4]),
        )[:4]
    else:
        best_missing_cnt, best_total, best_assignments, best_missing = _evaluate_subset(
            tuple(store_names), matrix
        )

    sublists_items: dict[str, list[dict[str, Any]]] = defaultdict(list)
    sublist_totals: dict[str, float] = defaultdict(float)

    for row in matrix:
        chosen = best_assignments.get(row["item_key"])
        if chosen is None:
            continue
        store = chosen["store"]
        sublists_items[store].append(
            {
                "product_id": row["item"].get("product_id") or row["item"].get("id"),
                "name": row["item"].get("name") or row["item_key"],
                "brand": row["item"].get("brand"),
                "size": row["item"].get("size"),
                "quantity": row["quantity"],
                "estimated_price": chosen["unit_price"],
                "line_total": chosen["line_total"],
                "store": store,
            }
        )
        sublist_totals[store] = round(sublist_totals[store] + float(chosen["line_total"]), 2)

    sublists: dict[str, dict[str, Any]] = {
        store: {
            "store": store,
            "parent_list_id": parent_list_id,
            "status": "OPEN",
            "assigned_member_ids": [],
            "items": items,
            "subtotal": sublist_totals[store],
        }
        for store, items in sorted(sublists_items.items())
    }

    single_store = comparison["cheapest_complete_store"]
    single_total = comparison["cheapest_complete_total"]
    savings_vs_single = (
        round(max(0.0, float(single_total) - best_total), 2)
        if single_total is not None and best_missing_cnt == 0
        else 0.0
    )

    if len(sublists) > 1 and savings_vs_single >= min_split_savings:
        recommended_strategy = "split_store"
    else:
        recommended_strategy = "single_store"

    return {
        "recommended_strategy": recommended_strategy,
        "split_total": best_total,
        "stores_used": list(sublists.keys()),
        "cheapest_single_store": single_store,
        "cheapest_single_total": single_total,
        "savings_vs_single_store": savings_vs_single,
        "sublists": sublists,
        "unmatched_items": best_missing,
        "comparison": comparison,
    }


def format_split_store_summary(optimization: dict[str, Any]) -> str:
    """Format a concise summary of a split-store basket optimisation."""
    sublists = optimization.get("sublists", {})
    if not sublists:
        return "No matching store prices found for this shopping list."

    lines: list[str] = []
    if optimization["recommended_strategy"] == "split_store":
        lines.append(
            f"Best split-store plan: {_format_rand(optimization['split_total'])} "
            f"(save {_format_rand(optimization['savings_vs_single_store'])} vs "
            f"{optimization['cheapest_single_store']} at {_format_rand(optimization['cheapest_single_total'])}):"
        )
    else:
        store = optimization.get("cheapest_single_store") or next(iter(sublists))
        lines.append(f"Best single-store plan: {store} — {_format_rand(optimization['split_total'])}:")

    for store, sublist in sublists.items():
        item_names = ", ".join(str(i["name"]) for i in sublist["items"])
        lines.append(f"• {store} ({_format_rand(sublist['subtotal'])}): {item_names}")

    if optimization.get("unmatched_items"):
        lines.append(f"Unmatched items: {', '.join(optimization['unmatched_items'])}")
    return "\n".join(lines)
