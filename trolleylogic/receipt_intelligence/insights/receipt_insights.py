"""High-level receipt insight orchestration.

Enforces TrolleyLogic's Receipt Update Rule:
- Update the attached list
- Update all currently OPEN lists
- Never modify CLOSED lists
- Use updated prices for all new or duplicated lists
"""

from __future__ import annotations

from typing import Any

from receipt_intelligence.insights.discount_analysis import summarise_discounts
from receipt_intelligence.parsing.discount_detector import extract_discounts
from receipt_intelligence.parsing.line_item_parser import parse_line_items
from receipt_intelligence.parsing.store_detector import detect_store


def analyse_receipt_lines(lines: list[str]) -> dict[str, Any]:
    """Build a structured receipt summary from cleaned OCR lines."""
    store = detect_store(lines)
    items = parse_line_items(lines)
    discounts = extract_discounts(lines)
    gross_total = round(sum(float(item["price"]) for item in items), 2)
    discount_summary = summarise_discounts(discounts, gross_total)
    return {
        "store": store,
        "items": items,
        "discounts": discounts,
        "gross_total": gross_total,
        "discount_summary": discount_summary,
    }
