"""Track personal price inflation per product across historical receipts."""

from __future__ import annotations

from collections import defaultdict
from typing import Any


def calculate_price_change_pct(previous_price: float, current_price: float) -> float:
    """Return percentage price change rounded to two decimals."""
    if previous_price <= 0:
        raise ValueError("previous_price must be greater than zero.")
    return round(((current_price - previous_price) / previous_price) * 100.0, 2)


def compute_personal_inflation(
    receipt_history: list[dict[str, Any]],
    product_id: str | None = None,
) -> list[dict[str, Any]]:
    """Compute chronological price changes per product across verified receipts.

    Each receipt record expects ``date`` (ISO string) and ``items`` containing
    ``product_id`` (or ``raw_name``) and ``unit_price`` (or ``price``).
    """
    observations: dict[str, list[tuple[str, float, str, str | None]]] = defaultdict(list)

    for receipt in receipt_history:
        date = str(receipt.get("date") or "")
        store = receipt.get("store")
        for item in receipt.get("items", []):
            key = str(item.get("product_id") or item.get("raw_name", "")).strip()
            if not key:
                continue
            if product_id and key != product_id:
                continue
            price = item.get("unit_price")
            if price is None:
                price = item.get("price")
            if price is None or float(price) <= 0:
                continue
            label = str(
                (item.get("matched_product") or {}).get("name")
                or item.get("name")
                or item.get("raw_name")
                or key
            )
            observations[key].append((date, round(float(price), 2), label, store))

    insights: list[dict[str, Any]] = []
    for key, entries in observations.items():
        if len(entries) < 2:
            continue
        entries.sort(key=lambda entry: entry[0])
        base_date, base_price, label, _ = entries[0]
        prev_date, prev_price, _, _ = entries[-2]
        latest_date, latest_price, _, latest_store = entries[-1]
        change_pct = calculate_price_change_pct(base_price, latest_price)
        recent_change_pct = calculate_price_change_pct(prev_price, latest_price)

        if change_pct > 0:
            direction = "increased"
            message = (
                f"Your {label} price increased {change_pct:g}% since {base_date} "
                f"(R{base_price:.2f} → R{latest_price:.2f})."
            )
        elif change_pct < 0:
            direction = "decreased"
            message = (
                f"Your {label} price decreased {abs(change_pct):g}% since {base_date} "
                f"(R{base_price:.2f} → R{latest_price:.2f})."
            )
        else:
            direction = "unchanged"
            message = f"Your {label} price stayed unchanged at R{latest_price:.2f} since {base_date}."

        insights.append(
            {
                "product_id": key,
                "name": label,
                "baseline_date": base_date,
                "baseline_price": base_price,
                "previous_date": prev_date,
                "previous_price": prev_price,
                "latest_date": latest_date,
                "latest_price": latest_price,
                "latest_store": latest_store,
                "change_pct": change_pct,
                "recent_change_pct": recent_change_pct,
                "direction": direction,
                "message": message,
            }
        )
    return insights
