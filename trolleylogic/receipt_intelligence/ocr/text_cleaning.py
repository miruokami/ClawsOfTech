"""Clean noisy OCR text produced from South African thermal till slips."""

from __future__ import annotations

import re
from datetime import datetime

_MULTI_SPACE_RE = re.compile(r"[ \t]+")
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_SEPARATOR_RE = re.compile(r"^[\s\-=_*~.#+]{3,}$")
_COMMA_PRICE_RE = re.compile(r"(\d+),(\d{2})(?=\s*[\*#AVZ\-\)]?\s*$)", re.IGNORECASE)

_DATE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(\d{4}[-/]\d{2}[-/]\d{2})\b"), "%Y-%m-%d"),
    (re.compile(r"\b(\d{2}[-/]\d{2}[-/]\d{4})\b"), "%d-%m-%Y"),
    (re.compile(r"\b(\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})\b"), "%d %b %Y"),
)


def normalise_decimal_commas(line: str) -> str:
    """Convert trailing comma-decimal prices such as ``119,00`` to ``119.00``."""
    return _COMMA_PRICE_RE.sub(r"\1.\2", line)


def clean_ocr_lines(raw_text: str) -> list[str]:
    """Split raw OCR output into trimmed, non-empty, normalised lines."""
    lines: list[str] = []
    for raw_line in raw_text.splitlines():
        line = _CONTROL_CHAR_RE.sub("", raw_line).replace("\u00a0", " ")
        line = _MULTI_SPACE_RE.sub(" ", line).strip()
        if not line or _SEPARATOR_RE.match(line):
            continue
        lines.append(normalise_decimal_commas(line))
    return lines


def extract_receipt_date(lines: list[str]) -> str | None:
    """Extract and normalise a receipt date to ISO ``YYYY-MM-DD`` format."""
    for line in lines:
        for pattern, date_fmt in _DATE_PATTERNS:
            match = pattern.search(line)
            if not match:
                continue
            raw = match.group(1).replace("/", "-")
            candidates = [date_fmt]
            if date_fmt == "%d %b %Y":
                candidates.append("%d %B %Y")
            for fmt in candidates:
                try:
                    return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
                except ValueError:
                    continue
    return None
