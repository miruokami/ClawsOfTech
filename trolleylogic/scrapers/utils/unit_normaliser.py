"""Unit parsing and normalisation helpers (e.g. '10 kg' -> base grams)."""

from __future__ import annotations

import re

_UNIT_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(kg|g|mg|l|lt|litre|litres|ml|pack|pk|x)\b",
    re.IGNORECASE,
)

_UNIT_FACTORS: dict[str, tuple[str, float]] = {
    "kg": ("g", 1000.0),
    "g": ("g", 1.0),
    "mg": ("g", 0.001),
    "l": ("ml", 1000.0),
    "lt": ("ml", 1000.0),
    "litre": ("ml", 1000.0),
    "litres": ("ml", 1000.0),
    "ml": ("ml", 1.0),
    "pack": ("unit", 1.0),
    "pk": ("unit", 1.0),
    "x": ("unit", 1.0),
}


def parse_unit(text: str) -> tuple[float, str] | None:
    """Parse pack size from product text into ``(base_quantity, base_unit)``.

    Examples:
        >>> parse_unit("Spekko Long Grain Rice 10kg")
        (10000.0, 'g')
        >>> parse_unit("Clover Full Cream Milk 2L")
        (2000.0, 'ml')
    """
    match = _UNIT_RE.search(text)
    if not match:
        return None
    value = float(match.group(1))
    raw_unit = match.group(2).lower()
    base_unit, factor = _UNIT_FACTORS[raw_unit]
    return (round(value * factor, 4), base_unit)


def normalise_size_label(text: str) -> str | None:
    """Return a canonical human-readable size label (e.g. ``10kg``, ``500g``, ``2L``)."""
    parsed = parse_unit(text)
    if not parsed:
        return None
    qty, unit = parsed
    if unit == "g" and qty >= 1000 and qty % 1000 == 0:
        return f"{int(qty // 1000)}kg"
    if unit == "g" and qty >= 1000:
        return f"{qty / 1000:g}kg"
    if unit == "ml" and qty >= 1000 and qty % 1000 == 0:
        return f"{int(qty // 1000)}L"
    if unit == "ml" and qty >= 1000:
        return f"{qty / 1000:g}L"
    return f"{qty:g}{unit}"
