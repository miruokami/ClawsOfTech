"""Unified WhatsApp bot query router for Flows 1–3.

- **Flow 1 (Cheapest Any Brand):** ``"10kg rice"``
- **Flow 2 (Brand-Specific):** ``"Tastic 10kg rice"``
- **Flow 3 (Switch-and-Save):** multi-line / comma-separated list, or prefixed with ``"list:"`` / ``"switch:"``
"""

from __future__ import annotations

import re
from typing import Any

from intelligence_engine.cheapest.cheapest_any_brand import (
    find_cheapest_any_brand,
    format_cheapest_any_brand_reply,
)
from intelligence_engine.cheapest.cheapest_by_brand import (
    detect_brand_in_query,
    find_cheapest_by_brand,
    format_cheapest_by_brand_reply,
)
from intelligence_engine.suggestions.combo_suggestions import suggest_combos_for_list
from intelligence_engine.suggestions.switch_and_save import (
    format_switch_and_save_reply,
    generate_switch_and_save,
)

_LIST_PREFIX_RE = re.compile(r"^\s*(?:list|switch|save)\s*:\s*", re.IGNORECASE)
_QTY_PREFIX_RE = re.compile(r"^\s*(\d+)\s*[xX]?\s+(.+)$")


def _resolve_list_line(raw_line: str, catalogue: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Resolve a free-text list entry like ``'2x Allsome 10kg rice'`` to a catalogue item."""
    text = raw_line.strip(" -•*\t")
    if not text:
        return None

    quantity = 1
    qty_match = _QTY_PREFIX_RE.match(text)
    if qty_match:
        possible_qty = int(qty_match.group(1))
        rest = qty_match.group(2).strip()
        # Avoid stripping pack sizes like "10 kg rice" or "2 L milk".
        if not re.match(r"^(?:kg|g|mg|l|lt|litre|litres|ml|pack|pk)\b", rest, re.IGNORECASE):
            quantity = possible_qty
            text = rest

    detected = detect_brand_in_query(text, catalogue)
    if detected is not None:
        brand, remaining = detected
        matched = find_cheapest_by_brand(brand, remaining, catalogue)
    else:
        matched = find_cheapest_any_brand(text, catalogue)

    if matched is None:
        return None
    resolved = dict(matched)
    resolved["quantity"] = quantity
    return resolved


def parse_shopping_list_message(
    message: str,
    catalogue: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Parse a multi-line or comma-separated WhatsApp shopping list against ``catalogue``."""
    cleaned = _LIST_PREFIX_RE.sub("", message).strip()
    raw_lines = [part.strip() for part in re.split(r"[\n,;]+", cleaned) if part.strip()]
    resolved: list[dict[str, Any]] = []
    for raw_line in raw_lines:
        item = _resolve_list_line(raw_line, catalogue)
        if item is not None:
            resolved.append(item)
    return resolved


def _is_shopping_list_message(message: str) -> bool:
    if _LIST_PREFIX_RE.match(message):
        return True
    parts = [part.strip() for part in re.split(r"[\n,;]+", message) if part.strip()]
    return len(parts) >= 2


def route_whatsapp_query(
    message: str,
    catalogue: list[dict[str, Any]],
    combos: list[dict[str, Any]] | None = None,
    allowed_stores: set[str] | list[str] | None = None,
    allow_different_size: bool = False,
) -> dict[str, Any]:
    """Route a WhatsApp text message to Flow 1, Flow 2, or Flow 3."""
    text = message.strip()
    if not text:
        return {
            "flow": "unknown",
            "intent": "empty_message",
            "reply": "Send a product (e.g. '10kg rice'), a brand query ('Tastic 10kg rice'), or your shopping list.",
            "data": None,
        }

    # Flow 3: Switch-and-Save on a shopping list
    if _is_shopping_list_message(text):
        scoped_catalogue = catalogue
        if allowed_stores:
            allowed_lc = {s.lower() for s in allowed_stores}
            scoped_catalogue = [
                p
                for p in catalogue
                if p.get("store_prices") or str(p.get("store") or "").lower() in allowed_lc
            ]
        shopping_list = parse_shopping_list_message(text, scoped_catalogue)
        suggestions = generate_switch_and_save(
            shopping_list,
            scoped_catalogue,
            allow_different_size=allow_different_size,
        )
        reply = format_switch_and_save_reply(suggestions)
        combo_hits: list[dict[str, Any]] = []
        if combos and shopping_list:
            combo_hits = suggest_combos_for_list(shopping_list, combos)
            if combo_hits:
                top = combo_hits[0]
                reply += f"\nCombo alert: {top.get('name')} — R{top.get('price')}"
        return {
            "flow": "flow_3_switch_and_save",
            "intent": "switch_and_save",
            "reply": reply,
            "data": {
                "resolved_items": shopping_list,
                "suggestions": suggestions,
                "combos": combo_hits,
            },
        }

    # Flow 2: Brand-specific lookup (e.g. "Tastic 10kg rice")
    detected = detect_brand_in_query(text, catalogue)
    if detected is not None:
        brand, remaining = detected
        result = find_cheapest_by_brand(brand, remaining, catalogue, allowed_stores=allowed_stores)
        reply = format_cheapest_by_brand_reply(brand, remaining, result)
        return {
            "flow": "flow_2_brand_specific",
            "intent": "cheapest_by_brand",
            "reply": reply,
            "data": result,
        }

    # Flow 1: Cheapest any brand (e.g. "10kg rice")
    result = find_cheapest_any_brand(text, catalogue, allowed_stores=allowed_stores)
    reply = format_cheapest_any_brand_reply(text, result)
    return {
        "flow": "flow_1_cheapest_any_brand",
        "intent": "cheapest_any_brand",
        "reply": reply,
        "data": result,
    }
