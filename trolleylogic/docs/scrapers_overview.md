# Scrapers Overview

The `scrapers/` package collects raw pricing and promotional data from South African retailers:

- **Retailers:** `shoprite/`, `checkers/`, `pnp/` (each has a fetcher and parser).
- **Documents & Media:** `pdf/` for weekly brochures and `images/` for promo flyer OCR.
- **Combo Detection:** `combos/` flags multi-buy promotions (`2 for R50`, `Combo`, `Buy 2 Get 1`).
- **Shared Utilities:** `utils/` provides logging, HTTP helpers, text cleaning, ZAR price parsing, and unit normalisation.

Outputs flow from `data/raw/*.json` into `data/clean/*.json`.
