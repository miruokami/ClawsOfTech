"""Track personal price inflation per product across historical receipts."""

from __future__ import annotations


def calculate_price_change_pct(previous_price: float, current_price: float) -> float:
    """Return percentage price change rounded to two decimals."""
    if previous_price <= 0:
        raise ValueError("previous_price must be greater than zero.")
    return round(((current_price - previous_price) / previous_price) * 100.0, 2)
