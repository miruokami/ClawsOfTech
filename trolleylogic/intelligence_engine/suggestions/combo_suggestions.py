"""Match shopping list items against active combo and multi-buy specials."""

from __future__ import annotations

from typing import Any


def suggest_combos_for_list(
    shopping_list: list[dict[str, Any]],
    combos: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return active combo deals whose title matches items in ``shopping_list``."""
    keywords = {str(item.get("name", "")).lower() for item in shopping_list if item.get("name")}
    matches: list[dict[str, Any]] = []
    for combo in combos:
        title = str(combo.get("name", "")).lower()
        if any(keyword in title for keyword in keywords):
            matches.append(combo)
    return matches
