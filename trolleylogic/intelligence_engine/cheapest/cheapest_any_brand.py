"""Find the cheapest matching product across all brands and stores (WhatsApp Flow 1)."""

from __future__ import annotations

from typing import Any

from intelligence_engine.cheapest.unit_price_calculator import (
    compute_effective_price,
    compute_unit_price_info,
)
from scrapers.utils.unit_normaliser import parse_unit


def _expand_store_offers(products: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalise flat per-store rows and nested ``store_prices`` maps into offer records."""
    offers: list[dict[str, Any]] = []
    for product in products:
        store_prices = product.get("store_prices")
        if isinstance(store_prices, dict) and store_prices:
            for store_name, detail in store_prices.items():
                offer = dict(product)
                offer["store"] = store_name
                if isinstance(detail, dict):
                    if detail.get("price") is not None:
                        offer["price"] = detail["price"]
                    offer["promo_price"] = detail.get("promo_price")
                    if detail.get("source") is not None:
                        offer["source"] = detail["source"]
                else:
                    offer["price"] = detail
                    offer["promo_price"] = None
                offers.append(offer)
        else:
            offers.append(dict(product))
    return offers


def _matches_query(query: str, product: dict[str, Any]) -> bool:
    """Check token and optional pack-size match against product name, brand, category, and size."""
    query_size = parse_unit(query)
    if query_size is not None:
        prod_size = parse_unit(str(product.get("size") or product.get("name") or ""))
        if prod_size is None:
            prod_size = parse_unit(str(product.get("name") or ""))
        if prod_size is None or prod_size != query_size:
            return False

    haystack = " ".join(
        str(product.get(field) or "")
        for field in ("brand", "name", "category", "size")
    ).lower()

    tokens = query.lower().split()
    for token in tokens:
        # Skip raw size token once already verified by parse_unit above (handles "10 kg" vs "10kg").
        if query_size is not None and parse_unit(token) == query_size:
            continue
        if token in {"kg", "g", "mg", "l", "lt", "litre", "litres", "ml"} and query_size is not None:
            continue
        if token not in haystack:
            return False
    return True


def _format_rand(value: float) -> str:
    return f"R{int(value)}" if float(value).is_integer() else f"R{value:.2f}"


def _filter_and_sort_offers(
    query: str,
    products: list[dict[str, Any]],
    allowed_stores: set[str] | list[str] | None = None,
    by_unit_price: bool = False,
) -> list[dict[str, Any]]:
    allowed_lc = {s.lower() for s in allowed_stores} if allowed_stores else None
    offers = _expand_store_offers(products)
    matches: list[dict[str, Any]] = []

    for offer in offers:
        if allowed_lc is not None and str(offer.get("store") or "").lower() not in allowed_lc:
            continue
        if not _matches_query(query, offer):
            continue
        effective = compute_effective_price(offer)
        if effective is None:
            continue
        offer["effective_price"] = effective
        offer["is_promo"] = (
            offer.get("promo_price") is not None
            and offer.get("price") is not None
            and float(offer["promo_price"]) < float(offer["price"])
        )
        info = compute_unit_price_info(offer)
        if info is not None:
            offer["unit_price"] = info["unit_price"]
            offer["unit_label"] = info["unit_label"]
            offer["base_unit"] = info["base_unit"]
        matches.append(offer)

    if by_unit_price:
        matches.sort(
            key=lambda p: (
                float(p["unit_price"]) if p.get("unit_price") is not None else float("inf"),
                float(p["effective_price"]),
            )
        )
    else:
        matches.sort(key=lambda p: float(p["effective_price"]))
    return matches


def find_top_cheapest(
    query: str,
    products: list[dict[str, Any]],
    limit: int = 3,
    allowed_stores: set[str] | list[str] | None = None,
    by_unit_price: bool = False,
) -> list[dict[str, Any]]:
    """Return the top ``limit`` cheapest matching offers."""
    if limit <= 0:
        return []
    return _filter_and_sort_offers(
        query,
        products,
        allowed_stores=allowed_stores,
        by_unit_price=by_unit_price,
    )[:limit]


def find_cheapest_any_brand(
    query: str,
    products: list[dict[str, Any]],
    allowed_stores: set[str] | list[str] | None = None,
    by_unit_price: bool = False,
) -> dict[str, Any] | None:
    """Return the lowest-priced matching offer across all brands and stores."""
    matches = _filter_and_sort_offers(
        query,
        products,
        allowed_stores=allowed_stores,
        by_unit_price=by_unit_price,
    )
    return matches[0] if matches else None


def format_cheapest_any_brand_reply(query: str, result: dict[str, Any] | None) -> str:
    """Format a concise WhatsApp Flow 1 reply."""
    if result is None:
        return f"No matching prices found for '{query}' today."
    brand = result.get("brand") or result.get("name") or query
    price = result.get("effective_price", result.get("price"))
    store = result.get("store") or "a tracked store"
    reply = f"Cheapest {query} today: {brand} — {_format_rand(float(price))} at {store}."
    extras: list[str] = []
    if result.get("is_promo"):
        extras.append("on promo")
    if result.get("unit_price") is not None and result.get("unit_label"):
        extras.append(f"{_format_rand(float(result['unit_price']))}/{result['unit_label'].split('/', 1)[1]}")
    if extras:
        reply += f" ({', '.join(extras)})"
    return reply
