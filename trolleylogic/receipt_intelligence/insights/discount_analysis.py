"""Summarise total and percentage savings captured via discounts and loyalty cards."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def summarise_discounts(discounts: list[dict[str, object]], gross_total: float) -> dict[str, float]:
    """Compute total discount savings and effective savings percentage."""
    total_saved = round(sum(float(d.get("amount", 0.0)) for d in discounts), 2)
    pct_saved = round((total_saved / gross_total) * 100.0, 2) if gross_total > 0 else 0.0
    return {"total_saved": total_saved, "savings_pct": pct_saved}


def analyse_discount_history(receipts: list[dict[str, Any]]) -> dict[str, Any]:
    """Aggregate discount savings across multiple analysed receipts."""
    total_gross = 0.0
    total_saved = 0.0
    by_store: dict[str, float] = defaultdict(float)

    for receipt in receipts:
        gross = float(receipt.get("gross_total", 0.0))
        summary = receipt.get("discount_summary") or summarise_discounts(
            receipt.get("discounts", []), gross
        )
        saved = float(summary.get("total_saved", 0.0))
        total_gross += gross
        total_saved += saved
        store = str(receipt.get("store") or "Unknown")
        by_store[store] = round(by_store[store] + saved, 2)

    avg_pct = round((total_saved / total_gross) * 100.0, 2) if total_gross > 0 else 0.0
    return {
        "receipt_count": len(receipts),
        "total_gross": round(total_gross, 2),
        "total_saved": round(total_saved, 2),
        "average_savings_pct": avg_pct,
        "savings_by_store": dict(by_store),
    }
