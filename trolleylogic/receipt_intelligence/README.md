# Receipt Intelligence

Turns user-uploaded South African till-slip photos into structured, verified price updates and personal spending insights.

## Pipeline
1. `ocr/` — Extract and clean raw text from receipt images.
2. `parsing/` — Detect retailer, line items, and loyalty/promo discounts.
3. `matching/` — Fuzzy-match receipt lines to `data/clean/products_clean.json`.
4. `insights/` — Calculate personal inflation and discount savings.

## Receipt Update Rule
Verified receipts update:
1. The attached list
2. All currently `OPEN` lists
3. The product database (for all future/duplicated lists)

`CLOSED` lists are **never** modified.
