"""Parse raw Pick n Pay payloads into the normalised TrolleyLogic product schema."""

from __future__ import annotations

from typing import Any

from scrapers.utils.text_cleaning import normalise_product_name, parse_zar_price
from scrapers.utils.unit_normaliser import normalise_size_label


def parse_pnp_item(raw_item: dict[str, Any]) -> dict[str, Any]:
    """Convert a raw Pick n Pay product record into a normalised dictionary."""
    raw_name = str(raw_item.get("name", ""))
    price = raw_item.get("price")
    if isinstance(price, str):
        price = parse_zar_price(price)
    return {
        "store": "Pick n Pay",
        "brand": raw_item.get("brand"),
        "name": normalise_product_name(raw_name),
        "size": raw_item.get("size") or normalise_size_label(raw_name),
        "price": float(price) if price is not None else None,
        "promo_price": raw_item.get("promo_price"),
        "source": "scraper",
    }
