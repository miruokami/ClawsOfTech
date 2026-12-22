"""Clean noisy OCR text produced from thermal till slips."""

from __future__ import annotations

import re

_MULTI_SPACE_RE = re.compile(r"[ \t]+")


def clean_ocr_lines(raw_text: str) -> list[str]:
    """Split raw OCR output into trimmed, non-empty, normalised lines."""
    lines: list[str] = []
    for raw_line in raw_text.splitlines():
        line = _MULTI_SPACE_RE.sub(" ", raw_line).strip()
        if line:
            lines.append(line)
    return lines
