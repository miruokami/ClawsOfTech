"""Unit price calculations (e.g. ZAR per kg / per L / per unit)."""

from __future__ import annotations


def calculate_unit_price(price: float, quantity: float, per: float = 1000.0) -> float:
    """Return cost normalised to ``per`` base units (e.g. ``per=1000`` for R/kg or R/L)."""
    if quantity <= 0:
        raise ValueError("quantity must be greater than zero.")
    return round((price / quantity) * per, 2)
