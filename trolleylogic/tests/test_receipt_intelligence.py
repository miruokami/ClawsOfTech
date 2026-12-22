"""Unit tests for receipt cleaning, parsing, matching, and insights."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from receipt_intelligence.insights.personal_inflation import calculate_price_change_pct
from receipt_intelligence.insights.receipt_insights import analyse_receipt_lines
from receipt_intelligence.matching.product_matcher import match_product
from receipt_intelligence.ocr.text_cleaning import clean_ocr_lines


def test_analyse_receipt_lines() -> None:
    raw = """
    SHOPRITE CHECKERS PTY LTD
    SPEKKO RICE 10KG 119.00
    CLOVER MILK 2L 34.99
    XTRA SAVINGS -10.00
    TOTAL 143.99
    """
    lines = clean_ocr_lines(raw)
    summary = analyse_receipt_lines(lines)
    assert summary["store"] == "Shoprite"
    assert len(summary["items"]) == 2
    assert summary["gross_total"] == 153.99
    assert summary["discount_summary"]["total_saved"] == 10.0


def test_product_matcher_and_inflation() -> None:
    catalogue = [
        {"id": "p1", "name": "Spekko Rice 10kg", "brand": "Spekko"},
        {"id": "p2", "name": "Tastic Rice 10kg", "brand": "Tastic"},
    ]
    match = match_product("SPEKKO RICE 10KG", catalogue)
    assert match is not None
    assert match["product"]["id"] == "p1"
    assert calculate_price_change_pct(100.0, 110.0) == 10.0
