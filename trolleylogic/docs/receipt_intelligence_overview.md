# Receipt Intelligence Overview

The `receipt_intelligence/` package converts till-slip photos into structured, verified price updates and personal insights:

1. **OCR (`ocr/`)** — Extracts raw text and cleans noisy thermal-receipt lines.
2. **Parsing (`parsing/`)** — Detects retailer, extracts line items, and identifies discounts/loyalty savings.
3. **Matching (`matching/`)** — Fuzzy-matches receipt descriptions to catalogue products.
4. **Insights (`insights/`)** — Computes personal inflation and discount savings summaries.

Verified receipt prices always take precedence over scraped prices, updating open and future lists while leaving closed lists untouched.
