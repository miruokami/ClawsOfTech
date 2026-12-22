"""Lightweight fuzzy string similarity helpers (no external deps required)."""

from __future__ import annotations

from difflib import SequenceMatcher


def similarity_score(a: str, b: str) -> float:
    """Return a normalised similarity score in ``[0.0, 1.0]``."""
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()
