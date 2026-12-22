"""High-level receipt intelligence pipeline and Receipt Update Rule engine.

Enforces TrolleyLogic's core Receipt Update Rule:
1. Update the attached list (actual prices, discounts, totals, mark purchased, optional missing items).
2. Update all currently ``OPEN`` lists containing matching products (estimated & store prices).
3. **Never** modify ``CLOSED`` lists — they are immutable historical records.
4. Update the product database (``source="receipt"`` overrides scraped prices, and create missing products)
   so all new or duplicated lists use the freshest prices.
"""

from __future__ import annotations

import copy
import re
from datetime import datetime, timezone
from typing import Any

from receipt_intelligence.insights.discount_analysis import summarise_discounts
from receipt_intelligence.matching.product_matcher import match_receipt_items
from receipt_intelligence.ocr.text_cleaning import extract_receipt_date
from receipt_intelligence.parsing.discount_detector import (
    extract_discounts,
    extract_reported_total_savings,
)
from receipt_intelligence.parsing.line_item_parser import (
    extract_printed_total,
    parse_line_items,
)
from receipt_intelligence.parsing.store_detector import detect_store
from scrapers.utils.unit_normaliser import normalise_size_label


def _slugify_id(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return f"prod_{slug[:40]}" if slug else "prod_unknown"


def _recalculate_list_totals(shopping_list: dict[str, Any]) -> None:
    items = shopping_list.get("items", [])
    estimated_total = 0.0
    actual_total = 0.0
    has_actual = False
    for item in items:
        qty = float(item.get("quantity", 1))
        if item.get("estimated_price") is not None:
            estimated_total += float(item["estimated_price"]) * qty
        if item.get("actual_price") is not None:
            actual_total += float(item["actual_price"]) * qty
            has_actual = True

    discounts = shopping_list.get("discounts", [])
    discount_total = round(sum(float(d.get("amount", 0.0)) for d in discounts), 2)
    net_actual = round(max(0.0, actual_total - discount_total), 2) if has_actual else None

    shopping_list["totals"] = {
        "estimated_total": round(estimated_total, 2),
        "actual_total": net_actual,
        "discount_total": discount_total,
        "savings": round(estimated_total - net_actual, 2) if net_actual is not None else 0.0,
    }


def analyse_receipt_lines(
    lines: list[str],
    catalogue: list[dict[str, Any]] | None = None,
    receipt_date: str | None = None,
    match_threshold: float = 0.62,
) -> dict[str, Any]:
    """Build a structured receipt summary from cleaned OCR lines."""
    store = detect_store(lines)
    detected_date = receipt_date or extract_receipt_date(lines)
    items = parse_line_items(lines)
    if catalogue is not None:
        items = match_receipt_items(items, catalogue, threshold=match_threshold)

    discounts = extract_discounts(lines)
    reported_total_savings = extract_reported_total_savings(lines)
    gross_total = round(sum(float(item["price"]) for item in items), 2)
    discount_summary = summarise_discounts(discounts, gross_total)
    net_total = round(max(0.0, gross_total - discount_summary["total_saved"]), 2)
    printed_total = extract_printed_total(lines)

    discrepancy: float | None = None
    total_matches: bool | None = None
    if printed_total is not None:
        discrepancy = round(net_total - printed_total, 2)
        total_matches = abs(discrepancy) <= 0.05

    return {
        "store": store,
        "date": detected_date,
        "items": items,
        "discounts": discounts,
        "reported_total_savings": reported_total_savings,
        "gross_total": gross_total,
        "net_total": net_total,
        "printed_total": printed_total,
        "discrepancy": discrepancy,
        "total_matches": total_matches,
        "discount_summary": discount_summary,
    }


def apply_receipt_updates(
    receipt_analysis: dict[str, Any],
    catalogue: list[dict[str, Any]],
    shopping_lists: list[dict[str, Any]],
    attached_list_id: str | None = None,
    add_missing_items: bool = True,
    create_missing_products: bool = True,
    updated_at: str | None = None,
) -> dict[str, Any]:
    """Apply a verified receipt without mutating caller inputs or ``CLOSED`` lists.

    Returns updated copies of ``catalogue`` and ``shopping_lists`` plus an audit summary.
    """
    timestamp = updated_at or datetime.now(timezone.utc).isoformat()
    store = receipt_analysis.get("store")
    receipt_date = receipt_analysis.get("date") or timestamp[:10]
    discounts = copy.deepcopy(receipt_analysis.get("discounts", []))

    new_catalogue = copy.deepcopy(catalogue)
    catalogue_by_id = {str(prod["id"]): prod for prod in new_catalogue if "id" in prod}

    price_updates: dict[str, float] = {}
    created_product_ids: list[str] = []
    updated_product_ids: list[str] = []

    # Step 1: Update product database (receipts override scraped prices).
    for item in receipt_analysis.get("items", []):
        unit_price = round(float(item.get("unit_price") or item["price"]), 2)
        product_id = item.get("product_id")

        if product_id and str(product_id) in catalogue_by_id:
            product = catalogue_by_id[str(product_id)]
            product["price"] = unit_price
            product["source"] = "receipt"
            product["updated_at"] = timestamp
            if store:
                store_prices = product.setdefault("store_prices", {})
                store_prices[store] = {
                    "price": unit_price,
                    "source": "receipt",
                    "updated_at": timestamp,
                }
            history = product.setdefault("price_history", [])
            history.append(
                {
                    "date": receipt_date,
                    "store": store,
                    "price": unit_price,
                    "source": "receipt",
                }
            )
            price_updates[str(product_id)] = unit_price
            if str(product_id) not in updated_product_ids:
                updated_product_ids.append(str(product_id))
        elif create_missing_products:
            raw_name = str(item.get("raw_name", "")).strip()
            new_id = _slugify_id(raw_name)
            while new_id in catalogue_by_id:
                new_id = f"{new_id}_x"
            new_product = {
                "id": new_id,
                "name": raw_name,
                "brand": None,
                "size": normalise_size_label(raw_name),
                "store": store,
                "price": unit_price,
                "source": "receipt",
                "updated_at": timestamp,
                "store_prices": (
                    {store: {"price": unit_price, "source": "receipt", "updated_at": timestamp}}
                    if store
                    else {}
                ),
                "price_history": [
                    {"date": receipt_date, "store": store, "price": unit_price, "source": "receipt"}
                ],
            }
            new_catalogue.append(new_product)
            catalogue_by_id[new_id] = new_product
            item["product_id"] = new_id
            price_updates[new_id] = unit_price
            created_product_ids.append(new_id)

    # Step 2: Update attached list and all OPEN lists; never touch CLOSED lists.
    new_lists = copy.deepcopy(shopping_lists)
    updated_open_list_ids: list[str] = []
    skipped_closed_list_ids: list[str] = []
    attached_updated = False

    for slist in new_lists:
        list_id = str(slist.get("id", ""))
        status = str(slist.get("status", "OPEN")).upper()

        if status == "CLOSED":
            skipped_closed_list_ids.append(list_id)
            continue

        is_attached = attached_list_id is not None and list_id == str(attached_list_id)
        list_changed = False
        existing_by_pid = {
            str(entry["product_id"]): entry
            for entry in slist.get("items", [])
            if entry.get("product_id") is not None
        }

        if is_attached:
            slist["discounts"] = discounts
            for receipt_item in receipt_analysis.get("items", []):
                pid = str(receipt_item["product_id"]) if receipt_item.get("product_id") else None
                qty = receipt_item.get("quantity", 1)
                unit_price = round(float(receipt_item.get("unit_price") or receipt_item["price"]), 2)
                if pid and pid in existing_by_pid:
                    entry = existing_by_pid[pid]
                    entry["actual_price"] = unit_price
                    entry["quantity"] = qty
                    entry["status"] = "purchased"
                    if store:
                        entry["store"] = store
                    list_changed = True
                elif add_missing_items:
                    new_entry = {
                        "product_id": pid,
                        "name": receipt_item.get("raw_name"),
                        "quantity": qty,
                        "estimated_price": unit_price,
                        "actual_price": unit_price,
                        "store": store,
                        "status": "purchased",
                    }
                    slist.setdefault("items", []).append(new_entry)
                    if pid:
                        existing_by_pid[pid] = new_entry
                    list_changed = True
            _recalculate_list_totals(slist)
            attached_updated = True
        else:
            for pid, latest_price in price_updates.items():
                if pid not in existing_by_pid:
                    continue
                entry = existing_by_pid[pid]
                entry["estimated_price"] = latest_price
                if store:
                    store_prices = entry.setdefault("store_prices", {})
                    store_prices[store] = latest_price
                entry["price_source"] = "receipt"
                list_changed = True
            if list_changed:
                _recalculate_list_totals(slist)
                updated_open_list_ids.append(list_id)

    return {
        "catalogue": new_catalogue,
        "shopping_lists": new_lists,
        "audit": {
            "attached_list_id": attached_list_id,
            "attached_updated": attached_updated,
            "updated_open_list_ids": updated_open_list_ids,
            "skipped_closed_list_ids": skipped_closed_list_ids,
            "updated_product_ids": updated_product_ids,
            "created_product_ids": created_product_ids,
        },
    }


def build_whatsapp_receipt_reply(
    receipt_analysis: dict[str, Any],
    inflation_insights: list[dict[str, Any]] | None = None,
) -> str:
    """Format a concise WhatsApp bot response summarising a processed till slip."""
    store = receipt_analysis.get("store") or "your store"
    item_count = len(receipt_analysis.get("items", []))
    net_total = receipt_analysis.get("net_total", 0.0)
    saved = receipt_analysis.get("discount_summary", {}).get("total_saved", 0.0)

    lines = [f"Receipt processed ({store}): {item_count} item(s), total R{net_total:.2f}."]
    if saved > 0:
        lines.append(f"You saved R{saved:.2f} in discounts.")
    if inflation_insights:
        lines.append(inflation_insights[0]["message"])
    return "\n".join(lines)
