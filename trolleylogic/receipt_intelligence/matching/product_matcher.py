"""Match raw receipt item descriptions against the clean product catalogue."""

from __future__ import annotations

from typing import Any

from receipt_intelligence.matching.fuzzy_matching import similarity_score


def match_product(
    raw_name: str,
    catalogue: list[dict[str, Any]],
    threshold: float = 0.65,
) -> dict[str, Any] | None:
    """Return the best matching catalogue product above ``threshold``, or None."""
    best_product: dict[str, Any] | None = None
    best_score = 0.0
    for product in catalogue:
        candidate = str(product.get("name", ""))
        score = similarity_score(raw_name, candidate)
        if score > best_score:
            best_score = score
            best_product = product
    if best_product is not None and best_score >= threshold:
        return {"product": best_product, "score": round(best_score, 3)}
    return None
