# Receipt Intelligence

Turns user-uploaded South African till-slip photos (or `.txt` OCR fixtures) into structured, verified price updates and personal spending insights.

## Pipeline
1. **`ocr/`** — Extract and clean raw text from receipt images (`pytesseract` + `Pillow` optional) or `.txt` fixtures, stripping separator lines, normalising comma decimals, and extracting ISO receipt dates.
2. **`parsing/`** — Detect SA retailers (disambiguating Shoprite vs. Checkers when headers contain `"SHOPRITE CHECKERS (PTY) LTD"`), extract line items with quantities & tax flags, extract loyalty/promo discounts without double-counting summary savings, and extract printed totals for reconciliation.
3. **`matching/`** — Expand common grocery abbreviations and fuzzy-match receipt lines to the product catalogue with pack-size compatibility checks (`2kg` never matches `10kg`).
4. **`insights/`** — Compute personal inflation, aggregate discount savings, WhatsApp-ready replies, and apply the **Receipt Update Rule** (`apply_receipt_updates()`).

## Receipt Update Rule
When a user confirms a verified receipt:
1. **Attached list** — Updates actual prices, discounts, totals, marks items `purchased`, and optionally adds missing items.
2. **All currently `OPEN` lists** — Updates estimated/store prices for matching products and recalculates totals.
3. **Product database** — Overrides prices with `source="receipt"`, records `price_history`, and creates missing products so new/duplicated lists use the latest prices.
4. **`CLOSED` lists** — **Never modified** (locked historical records).
