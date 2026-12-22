"""Unit and integration tests for receipt cleaning, parsing, matching, insights, and update logic."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from receipt_intelligence.insights.discount_analysis import analyse_discount_history
from receipt_intelligence.insights.personal_inflation import (
    calculate_price_change_pct,
    compute_personal_inflation,
)
from receipt_intelligence.insights.receipt_insights import (
    analyse_receipt_lines,
    apply_receipt_updates,
    build_whatsapp_receipt_reply,
)
from receipt_intelligence.matching.product_matcher import match_product
from receipt_intelligence.ocr.receipt_ocr import extract_receipt_text
from receipt_intelligence.ocr.text_cleaning import clean_ocr_lines, extract_receipt_date
from receipt_intelligence.parsing.store_detector import detect_store

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "sample_receipts"


def test_shoprite_fixture_end_to_end() -> None:
    raw = extract_receipt_text(FIXTURES / "shoprite_sample.txt")
    lines = clean_ocr_lines(raw)
    summary = analyse_receipt_lines(lines)

    assert summary["store"] == "Shoprite"
    assert summary["date"] == "2026-01-15"
    assert len(summary["items"]) == 3
    assert summary["gross_total"] == 171.98
    assert summary["discount_summary"]["total_saved"] == 10.0
    assert summary["reported_total_savings"] == 10.0
    assert summary["net_total"] == 161.98
    assert summary["printed_total"] == 161.98
    assert summary["total_matches"] is True


def test_checkers_disambiguates_legal_entity_and_qty_multiplier() -> None:
    raw = extract_receipt_text(FIXTURES / "checkers_sample.txt")
    lines = clean_ocr_lines(raw)
    summary = analyse_receipt_lines(lines)

    assert summary["store"] == "Checkers"
    assert summary["date"] == "2026-03-04"
    assert len(summary["items"]) == 2
    oil = summary["items"][1]
    assert oil["quantity"] == 2
    assert oil["unit_price"] == 39.99
    assert oil["price"] == 79.98
    assert summary["discount_summary"]["total_saved"] == 12.0
    assert summary["net_total"] == 206.98
    assert summary["total_matches"] is True


def test_pnp_comma_decimals_and_parenthesised_discount() -> None:
    raw = extract_receipt_text(FIXTURES / "pnp_sample.txt")
    lines = clean_ocr_lines(raw)
    summary = analyse_receipt_lines(lines)

    assert summary["store"] == "Pick n Pay"
    assert summary["date"] == "2026-02-18"
    assert len(summary["items"]) == 2
    assert summary["gross_total"] == 173.40
    assert summary["discount_summary"]["total_saved"] == 5.0
    assert summary["net_total"] == 168.40
    assert summary["total_matches"] is True


def test_store_detector_and_date_formats() -> None:
    assert detect_store(["CHECKERS LIQUORSHOP", "SHOPRITE CHECKERS PTY LTD"]) == "Checkers"
    assert detect_store(["SHOPRITE MINI", "SHOPRITE CHECKERS PTY LTD"]) == "Shoprite"
    assert extract_receipt_date(["Issued 12 Jan 2026"]) == "2026-01-12"


def test_product_matcher_respects_pack_size_and_abbreviations() -> None:
    catalogue = [
        {"id": "p_rice_2", "name": "Spekko Long Grain Rice 2kg", "size": "2kg", "brand": "Spekko"},
        {"id": "p_rice_10", "name": "Spekko Long Grain Rice 10kg", "size": "10kg", "brand": "Spekko"},
        {"id": "p_milk_2", "name": "Clover Full Cream Milk 2L", "size": "2L", "brand": "Clover"},
    ]
    rice_match = match_product("SPEKKO LG RICE 10KG", catalogue)
    assert rice_match is not None
    assert rice_match["product"]["id"] == "p_rice_10"

    milk_match = match_product("CLOVER FC MILK 2L", catalogue)
    assert milk_match is not None
    assert milk_match["product"]["id"] == "p_milk_2"

    # Explicit 5kg pack must not falsely match 2kg or 10kg rice.
    assert match_product("SPEKKO LG RICE 5KG", catalogue) is None


def test_personal_inflation_and_discount_history() -> None:
    catalogue = [{"id": "p_rice_10", "name": "Spekko Long Grain Rice 10kg", "size": "10kg"}]
    r1 = analyse_receipt_lines(clean_ocr_lines(extract_receipt_text(FIXTURES / "shoprite_sample.txt")), catalogue)
    r2 = analyse_receipt_lines(clean_ocr_lines(extract_receipt_text(FIXTURES / "pnp_sample.txt")), catalogue)

    assert calculate_price_change_pct(119.0, 130.9) == 10.0
    insights = compute_personal_inflation([r1, r2], product_id="p_rice_10")
    assert len(insights) == 1
    assert insights[0]["change_pct"] == 10.0
    assert insights[0]["direction"] == "increased"
    assert "10%" in insights[0]["message"]

    reply = build_whatsapp_receipt_reply(r2, insights)
    assert "Pick n Pay" in reply
    assert "R168.40" in reply
    assert "R5.00" in reply
    assert "10%" in reply

    agg = analyse_discount_history([r1, r2])
    assert agg["receipt_count"] == 2
    assert agg["total_saved"] == 15.0
    assert agg["savings_by_store"] == {"Shoprite": 10.0, "Pick n Pay": 5.0}


def test_receipt_update_rule_protects_closed_lists() -> None:
    catalogue = [
        {"id": "p_rice_10", "name": "Spekko Long Grain Rice 10kg", "size": "10kg", "price": 115.0, "source": "scraper"},
    ]
    closed_list = {
        "id": "list_closed",
        "status": "CLOSED",
        "items": [{"product_id": "p_rice_10", "quantity": 1, "estimated_price": 115.0, "actual_price": 115.0, "status": "purchased"}],
        "totals": {"estimated_total": 115.0, "actual_total": 115.0, "savings": 0.0},
    }
    shopping_lists = [
        {
            "id": "list_attached",
            "status": "OPEN",
            "items": [{"product_id": "p_rice_10", "quantity": 1, "estimated_price": 115.0, "actual_price": None, "status": "pending"}],
        },
        {
            "id": "list_other_open",
            "status": "OPEN",
            "items": [{"product_id": "p_rice_10", "quantity": 2, "estimated_price": 115.0, "actual_price": None, "status": "pending"}],
        },
        copy.deepcopy(closed_list),
    ]
    analysis = analyse_receipt_lines(
        clean_ocr_lines(extract_receipt_text(FIXTURES / "pnp_sample.txt")),
        catalogue=catalogue,
    )
    result = apply_receipt_updates(
        analysis,
        catalogue=catalogue,
        shopping_lists=shopping_lists,
        attached_list_id="list_attached",
        add_missing_items=True,
        create_missing_products=True,
        updated_at="2026-02-18T10:00:00+00:00",
    )

    # 1. Product DB overridden by receipt + missing product (Jungle Oats) created.
    updated_rice = next(p for p in result["catalogue"] if p["id"] == "p_rice_10")
    assert updated_rice["price"] == 130.9
    assert updated_rice["source"] == "receipt"
    assert updated_rice["store_prices"]["Pick n Pay"]["price"] == 130.9
    assert len(updated_rice["price_history"]) == 1
    assert len(result["audit"]["created_product_ids"]) == 1

    # 2. Attached list updated with actual prices, purchased status, missing item, and discounts.
    attached = next(sl for sl in result["shopping_lists"] if sl["id"] == "list_attached")
    assert len(attached["items"]) == 2
    assert all(item["status"] == "purchased" for item in attached["items"])
    assert attached["totals"]["actual_total"] == 168.4

    # 3. Other OPEN list got refreshed estimated prices and recalculated totals.
    other_open = next(sl for sl in result["shopping_lists"] if sl["id"] == "list_other_open")
    assert other_open["items"][0]["estimated_price"] == 130.9
    assert other_open["items"][0]["store_prices"]["Pick n Pay"] == 130.9
    assert other_open["totals"]["estimated_total"] == 261.8

    # 4. CLOSED list remained completely unchanged.
    after_closed = next(sl for sl in result["shopping_lists"] if sl["id"] == "list_closed")
    assert after_closed == closed_list
    assert result["audit"]["skipped_closed_list_ids"] == ["list_closed"]

    # Caller inputs were not mutated.
    assert catalogue[0]["price"] == 115.0
    assert shopping_lists[0]["items"][0]["actual_price"] is None
