# Intelligence Engine Overview

The `intelligence_engine/` package powers consumer-facing recommendations across the mobile app and WhatsApp bot:

- **`cheapest/`** — Finds the lowest price across all brands or for a specific brand, and normalises prices to unit rates (`R/kg`, `R/L`).
- **`suggestions/`** — Generates switch-and-save brand swaps and matches shopping lists to active combo deals.
- **`nutrition/`** — Links nutrition metadata and computes nutrient-per-rand value metrics.
