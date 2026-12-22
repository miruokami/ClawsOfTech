"""Match shopping list items against active combo and multi-buy specials."""

from __future__ import annotations

import re
from typing import Any

_STOPWORDS = {"the", "and", "for", "with", "pack", "combo", "special", "deal"}
_WORD_RE = re.compile(r"[a-z0-9]+")


def _significant_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in _WORD_RE.findall(text.lower())
        if len(tok) >= 2 and tok not in _STOPWORDS
    }


def suggest_combos_for_list(
    shopping_list: list[dict[str, Any]],
    combos: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return active combo deals relevant to ``shopping_list``, ranked by savings."""
    list_token_sets = [
        _significant_tokens(str(item.get("name", "")))
        for item in shopping_list
        if item.get("name")
    ]
    matches: list[dict[str, Any]] = []
    for combo in combos:
        title = str(combo.get("name", ""))
        combo_tokens = _significant_tokens(title)
        title_lc = title.lower()
        exact_hit = any(
            str(item.get("name", "")).lower() in title_lc
            for item in shopping_list
            if item.get("name")
        )
        token_hit = any(len(tokens & combo_tokens) >= 2 for tokens in list_token_sets if tokens)
        if not (exact_hit or token_hit):
            continue

        enriched = dict(combo)
        regular_total = combo.get("regular_total")
        combo_price = combo.get("price")
        if regular_total is not None and combo_price is not None:
            enriched["combo_savings"] = round(max(0.0, float(regular_total) - float(combo_price)), 2)
        else:
            enriched["combo_savings"] = 0.0
        matches.append(enriched)

    matches.sort(key=lambda c: float(c.get("combo_savings", 0.0)), reverse=True)
    return matches
