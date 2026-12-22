"""Generate switch-and-save recommendations across a shopping list."""

from __future__ import annotations

from typing import Any

from intelligence_engine.suggestions.brand_switching import find_cheaper_brand_alternative


def generate_switch_and_save(
    shopping_list: list[dict[str, Any]],
    catalogue: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return a list of cheaper brand/store switch suggestions for ``shopping_list``."""
    suggestions: list[dict[str, Any]] = []
    for item in shopping_list:
        suggestion = find_cheaper_brand_alternative(item, catalogue)
        if suggestion is not None:
            suggestions.append(suggestion)
    return suggestions
