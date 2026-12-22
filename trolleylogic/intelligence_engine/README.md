# Intelligence Engine

Powers TrolleyLogic's price comparisons, WhatsApp bot Flows 1–3, switch-and-save recommendations, split-store basket optimisation, and nutrition-value analytics.

## Modules
- **`cheapest/`**
  - `unit_price_calculator.py` — Promo-aware `compute_effective_price()`, automatic pack-size unit pricing (`R/kg`, `R/L`, `R/unit`), enrichment, and `rank_by_unit_price()`.
  - `cheapest_any_brand.py` — **WhatsApp Flow 1** cheapest lookup across flat rows and `store_prices` maps, top-N offers, and reply formatting.
  - `cheapest_by_brand.py` — **WhatsApp Flow 2** brand-specific lookup, `detect_brand_in_query()`, and reply formatting.
- **`suggestions/`**
  - `brand_switching.py` — Identical-pack and optional cross-size unit-price brand switching with promo awareness and quantity-scaled savings.
  - `switch_and_save.py` — **WhatsApp Flow 3** full-list switch-and-save ranking, summary, and reply formatting.
  - `combo_suggestions.py` — Token-based combo matching and savings ranking.
  - `split_store_optimizer.py` — Single-store basket comparison (`compare_stores()`), split-store optimisation with optional `max_stores` cap (`optimize_split_store()`), Flow 7-ready sublists, and summary formatting.
- **`nutrition/`** — Nutrition lookup and `rank_by_nutrient_value()` (grams per Rand).
- **`whatsapp_router.py`** — Unified entry point routing incoming WhatsApp text messages to Flow 1, Flow 2, or Flow 3 (plus combo alerts).
