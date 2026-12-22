"""Match raw receipt item descriptions against the clean product catalogue."""

from __future__ import annotations

from typing import Any

from receipt_intelligence.matching.fuzzy_matching import similarity_score
from scrapers.utils.unit_normaliser import normalise_size_label


def _sizes_compatible(raw_name: str, product: dict[str, Any]) -> bool:
    """Prevent matching conflicting explicit pack sizes (e.g. 2kg vs 10kg)."""
    raw_size = normalise_size_label(raw_name)
    if not raw_size:
        return True
    prod_size_raw = product.get("size") or product.get("name", "")
    prod_size = normalise_size_label(str(prod_size_raw))
    if not prod_size:
        return True
    return raw_size.lower() == prod_size.lower()


def match_product(
    raw_name: str,
    catalogue: list[dict[str, Any]],
    threshold: float = 0.62,
) -> dict[str, Any] | None:
    """Return the best matching catalogue product above ``threshold``, or None."""
    best_product: dict[str, Any] | None = None
    best_score = 0.0
    for product in catalogue:
        if not _sizes_compatible(raw_name, product):
            continue
        candidate = str(product.get("name", ""))
        score = similarity_score(raw_name, candidate)
        if score > best_score:
            best_score = score
            best_product = product
    if best_product is not None and best_score >= threshold:
        return {"product": best_product, "score": round(best_score, 3)}
    return None


def match_receipt_items(
    items: list[dict[str, Any]],
    catalogue: list[dict[str, Any]],
    threshold: float = 0.62,
) -> list[dict[str, Any]]:
    """Annotate parsed receipt line items with catalogue matches or ``new_product`` status."""
    matched: list[dict[str, Any]] = []
    for item in items:
        enriched = dict(item)
        result = match_product(str(item.get("raw_name", "")), catalogue, threshold=threshold)
        if result is not None:
            enriched["matched_product"] = result["product"]
            enriched["product_id"] = result["product"].get("id")
            enriched["match_score"] = result["score"]
            enriched["match_status"] = "matched"
        else:
            enriched["matched_product"] = None
            enriched["product_id"] = None
            enriched["match_score"] = 0.0
            enriched["match_status"] = "new_product"
        matched.append(enriched)
    return matched
