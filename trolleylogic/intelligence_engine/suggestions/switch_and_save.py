"""Generate switch-and-save recommendations across a shopping list (WhatsApp Flow 3)."""

from __future__ import annotations

from typing import Any

from intelligence_engine.cheapest.cheapest_any_brand import _format_rand
from intelligence_engine.suggestions.brand_switching import find_cheaper_brand_alternative


def generate_switch_and_save(
    shopping_list: list[dict[str, Any]],
    catalogue: list[dict[str, Any]],
    allow_different_size: bool = False,
    min_savings: float = 0.0,
) -> list[dict[str, Any]]:
    """Return cheaper brand/store switch suggestions sorted by highest total savings."""
    suggestions: list[dict[str, Any]] = []
    for item in shopping_list:
        suggestion = find_cheaper_brand_alternative(
            item,
            catalogue,
            min_savings=min_savings,
            allow_different_size=allow_different_size,
        )
        if suggestion is not None:
            suggestions.append(suggestion)
    suggestions.sort(key=lambda entry: float(entry.get("total_savings", entry["savings"])), reverse=True)
    return suggestions


def summarise_switch_and_save(suggestions: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarise total projected savings and human-readable swap messages."""
    total_savings = round(
        sum(float(entry.get("total_savings", entry["savings"])) for entry in suggestions),
        2,
    )
    return {
        "suggestion_count": len(suggestions),
        "total_savings": total_savings,
        "messages": [entry["message"] for entry in suggestions],
    }


def format_switch_and_save_reply(suggestions: list[dict[str, Any]]) -> str:
    """Format a concise WhatsApp Flow 3 switch-and-save reply."""
    if not suggestions:
        return "Your list already looks great — no cheaper brand switches found today."
    summary = summarise_switch_and_save(suggestions)
    if len(suggestions) == 1:
        return summary["messages"][0]
    lines = summary["messages"] + [f"Total potential savings: {_format_rand(summary['total_savings'])}."]
    return "\n".join(lines)
