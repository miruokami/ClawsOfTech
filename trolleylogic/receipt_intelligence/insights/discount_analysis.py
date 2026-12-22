"""Summarise total and percentage savings captured via discounts and loyalty cards."""

from __future__ import annotations


def summarise_discounts(discounts: list[dict[str, object]], gross_total: float) -> dict[str, float]:
    """Compute total discount savings and effective savings percentage."""
    total_saved = round(sum(float(d.get("amount", 0.0)) for d in discounts), 2)
    pct_saved = round((total_saved / gross_total) * 100.0, 2) if gross_total > 0 else 0.0
    return {"total_saved": total_saved, "savings_pct": pct_saved}
