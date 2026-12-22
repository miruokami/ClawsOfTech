"""Parse individual purchased items, quantities, and totals from receipt OCR lines."""

from __future__ import annotations

import re

from receipt_intelligence.parsing.discount_detector import is_discount_line, is_summary_savings_line

# Matches optional trailing tax flags common on SA till slips (e.g. "*", "#", "A", "V", "Z").
_ITEM_PRICE_RE = re.compile(r"^(.+?)\s+R?\s*(\d+(?:\.\d{2}))\s*([*#AVZ])?$", re.IGNORECASE)
_INLINE_QTY_RE = re.compile(r"^(.+?)\s+(\d+)\s*[xX@]\s*R?\s*(\d+(?:\.\d{2}))\s+R?\s*(\d+(?:\.\d{2}))\s*([*#AVZ])?$")
_PRINTED_TOTAL_RE = re.compile(r"^(?:grand\s+|amount\s+)?total(?:\s+due)?\s*:?\s*R?\s*(\d+(?:\.\d{2}))\s*$", re.IGNORECASE)
_SKIP_KEYWORDS = (
    "subtotal",
    "sub-total",
    "sub total",
    "total due",
    "total items",
    "total ",
    "vat ",
    "vat@",
    "change",
    "cash",
    "card",
    "eft",
    "tender",
    "balance",
    "auth ",
    "approval",
    "receipt no",
    "invoice",
    "tax invoice",
    "cashier",
    "operator",
    "thank you",
    "tel:",
    "date:",
    "time:",
)


def _should_skip_line(line: str) -> bool:
    lower = line.lower().strip()
    if lower == "total" or is_discount_line(line) or is_summary_savings_line(line):
        return True
    if any(keyword in lower for keyword in _SKIP_KEYWORDS):
        return True
    # Skip standalone card/date/phone-like numeric lines.
    if re.fullmatch(r"[\d\s\-/:]+", line):
        return True
    return False


def extract_printed_total(lines: list[str]) -> float | None:
    """Extract the receipt's printed final ``TOTAL`` amount if present."""
    for line in reversed(lines):
        if "sub" in line.lower() or "saving" in line.lower() or "items" in line.lower():
            continue
        match = _PRINTED_TOTAL_RE.match(line.strip())
        if match:
            return round(float(match.group(1)), 2)
    return None


def parse_line_items(lines: list[str]) -> list[dict[str, object]]:
    """Extract structured line items from cleaned receipt OCR lines."""
    items: list[dict[str, object]] = []
    for idx, line in enumerate(lines):
        if _should_skip_line(line):
            continue

        inline_qty = _INLINE_QTY_RE.match(line)
        if inline_qty:
            name = inline_qty.group(1).strip()
            qty = int(inline_qty.group(2))
            unit_price = round(float(inline_qty.group(3)), 2)
            total_price = round(float(inline_qty.group(4)), 2)
            tax_flag = inline_qty.group(5)
            if name and total_price > 0 and qty > 0:
                items.append(
                    {
                        "raw_name": name,
                        "quantity": qty,
                        "unit_price": unit_price,
                        "price": total_price,
                        "tax_flag": tax_flag.upper() if tax_flag else None,
                        "line_index": idx,
                    }
                )
            continue

        match = _ITEM_PRICE_RE.match(line)
        if not match:
            continue
        name = match.group(1).strip(" -:")
        price = round(float(match.group(2)), 2)
        tax_flag = match.group(3)
        if name and price > 0 and not re.fullmatch(r"\d+(?:\.\d+)?", name):
            items.append(
                {
                    "raw_name": name,
                    "quantity": 1,
                    "unit_price": price,
                    "price": price,
                    "tax_flag": tax_flag.upper() if tax_flag else None,
                    "line_index": idx,
                }
            )
    return items
