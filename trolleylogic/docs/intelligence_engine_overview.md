# Intelligence Engine Overview

The `intelligence_engine/` package powers consumer-facing recommendations across the mobile app and WhatsApp bot:

- **`cheapest/`** — Finds the lowest active (promo-aware) price across all brands or for a specific brand, expands both flat rows and nested `store_prices` maps, normalises prices to unit rates (`R/kg`, `R/L`, `R/unit`), and ranks comparable products by unit cost.
- **`suggestions/`** — Generates switch-and-save brand swaps (same pack size or cross-size by unit price), matches shopping lists to active combo deals, compares single-store basket totals, and computes optimal split-store sublists (with optional `max_stores` cap and Flow 7 family-assignment fields).
- **`nutrition/`** — Links nutrition metadata and ranks products by nutrient grams per Rand.
- **`whatsapp_router.py`** — Routes free-text WhatsApp messages cleanly to **Flow 1** (`"10kg rice"`), **Flow 2** (`"Tastic 10kg rice"`), and **Flow 3** (multi-line/comma-separated list switch-and-save + combo alert).
