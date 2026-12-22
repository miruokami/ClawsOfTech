"""Lightweight fuzzy string similarity helpers tuned for SA till slips."""

from __future__ import annotations

import re
from difflib import SequenceMatcher

_ABBREVIATIONS: dict[str, str] = {
    "lg": "long grain",
    "fc": "full cream",
    "lf": "low fat",
    "ff": "fat free",
    "wht": "white",
    "brn": "brown",
    "choc": "chocolate",
    "s/flower": "sunflower",
    "ltr": "l",
    "lt": "l",
    "pk": "pack",
    "pck": "pack",
    "pkt": "pack",
    "slcd": "sliced",
}
_TOKEN_RE = re.compile(r"[a-z0-9/]+")


def normalise_for_matching(text: str) -> str:
    """Lowercase, expand common grocery abbreviations, and collapse spaces."""
    tokens = _TOKEN_RE.findall(text.lower())
    expanded: list[str] = []
    for token in tokens:
        expanded.extend(_ABBREVIATIONS.get(token, token).split())
    return " ".join(expanded)


def similarity_score(a: str, b: str) -> float:
    """Return a blended sequence + token similarity score in ``[0.0, 1.0]``."""
    norm_a = normalise_for_matching(a)
    norm_b = normalise_for_matching(b)
    if not norm_a or not norm_b:
        return 0.0
    if norm_a == norm_b:
        return 1.0

    seq_ratio = SequenceMatcher(None, norm_a, norm_b).ratio()
    tokens_a = set(norm_a.split())
    tokens_b = set(norm_b.split())
    union_size = len(tokens_a | tokens_b)
    jaccard = len(tokens_a & tokens_b) / union_size if union_size else 0.0
    # Weight containment slightly to help abbreviated receipt lines match full titles.
    containment = len(tokens_a & tokens_b) / min(len(tokens_a), len(tokens_b))
    return round((0.45 * seq_ratio) + (0.35 * jaccard) + (0.20 * containment), 4)
