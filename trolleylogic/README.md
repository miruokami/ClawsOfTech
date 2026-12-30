# TrolleyLogic

> **A [ClawsOfTech](../README.md) project** — Practical AI-powered software for everyday problems.
>
> **Shop smarter. Spend less. Stress less.**

An AI-powered **South African grocery price intelligence, receipt intelligence, and collaborative shopping platform**. TrolleyLogic centralises prices across major SA retailers (Shoprite, Checkers, Pick n Pay, and more), builds smart shopping lists with real-time totals, compares and splits baskets across stores, runs a fast WhatsApp bot, and uses OCR + AI receipt scanning so **real till slips continuously keep prices accurate**.

---

## Table of Contents

- [Why TrolleyLogic?](#why-trolleylogic)
- [Core Value & Guiding Principles](#core-value--guiding-principles)
- [Key Capabilities](#key-capabilities)
- [The Receipt Update Rule](#the-receipt-update-rule)
- [WhatsApp Bot User Flows](#whatsapp-bot-user-flows)
- [End-to-End App User Flows (1–12)](#end-to-end-app-user-flows-112)
- [Architecture & Data Loop](#architecture--data-loop)
- [Repository Structure](#repository-structure)
- [Getting Started](#getting-started)
- [Target Users](#target-users)
- [Success Metrics](#success-metrics)
- [Constraints & Assumptions](#constraints--assumptions)
- [Roadmap & Future Opportunities](#roadmap--future-opportunities)
- [License](#license)

---

## Why TrolleyLogic?

South African households frequently walk into stores without knowing whether their budget will cover their list:

- Prices vary widely between retailers for the exact same product and pack size.
- Checking specials across flyers, PDFs, and websites by hand is slow and stressful.
- Estimating totals in the queue is awkward, and families often split up to check prices manually.
- Till slips hold the most accurate price data in retail—yet are thrown away and never reused.
- No single South African platform unifies **real-time prices, deals/combos, smart lists, multi-store split optimisation, AI receipts, family coordination, and WhatsApp queries**.

**TrolleyLogic** closes that loop by turning scraped retail data, flyers, and user-verified receipts into actionable savings—on mobile and directly inside WhatsApp.

---

## Core Value & Guiding Principles

### Competitive Edge
Combines **shopping lists + multi-store price comparison + AI receipt intelligence + family coordination + WhatsApp access + shopper rewards** in one South African-first ecosystem.

### Guiding Principles
1. **Accuracy first** — verified receipt prices override scraped data.
2. **User-driven freshness** — crowdsourced till slips keep store pricing current.
3. **Transparency** — savings, unit prices, and brand trade-offs are shown clearly.
4. **Family-centric** — built for households shopping together with explicit consent.
5. **Scalable architecture** — modular pipelines designed for national retail expansion.

---

## Key Capabilities

| Area | What It Does |
| --- | --- |
| **Product Catalog** | Normalised product names, pack sizes, images, store-specific prices, discounts, deals, combos, and city/suburb availability. |
| **Price & Flyer Scraping** | Automated scrapers for Shoprite, Checkers, and Pick n Pay, plus PDF specials, image OCR, and combo detection. |
| **Smart Shopping Lists** | Add catalogue or custom items, auto-populate estimated prices, calculate live totals, and duplicate lists with the latest prices. |
| **Store Comparison & Split-Store Optimisation** | Compare total basket cost per store, highlight the cheapest single-store option, or split the list across stores into optimised sublists. |
| **Intelligence Engine** | Cheapest any-brand lookup, brand-specific lookup, unit-price normalisation, switch-and-save suggestions, combo suggestions, and nutrition-value lookup. |
| **Receipt AI & Insights** | OCR and line-item parsing for till slips, store & discount detection, fuzzy product matching, personal inflation tracking, and discount analysis. |
| **Family Coordination** | Consent-based family groups with members assigned to specific stores or sublists and shared progress tracking. |
| **Shopping Mode** | In-store checklist to mark items *found*, *not found*, or *replaced*, update shelf prices manually, and view nearest stores. |
| **WhatsApp Assistant** | Instant queries for cheapest items, brand checks, switch-and-save lists, and receipt photo inflation checks. |
| **Rewards System** | Earn points for uploading receipts, completing lists, and contributing missing products (future redemption for cash or vouchers). |

---

## The Receipt Update Rule

Every receipt uploaded and confirmed by the user follows a strict four-part rule to keep both **live pricing** and **historical records** trustworthy:

1. **Attached list:** Update actual prices, discounts, and totals; mark items as *purchased*; create missing products if needed.
2. **All currently `OPEN` lists:** Update estimated prices, store-specific prices, and discount info for matching products, then recalculate totals.
3. **`CLOSED` lists — never modified:** Closed lists are immutable historical records and must remain unchanged.
4. **New or duplicated lists:** Always initialise with the latest updated prices, store-specific data, and active discounts.

---

## WhatsApp Bot User Flows

### Flow 1 — Cheapest Item Finder
- **User:** `"10kg rice"`
- **Pipeline:** `intelligence_engine/cheapest/cheapest_any_brand.py`
- **Reply:** `"Cheapest 10kg rice today: Spekko — R119 at Shoprite."`

### Flow 2 — Brand-Specific Search
- **User:** `"Tastic 10kg rice"`
- **Pipeline:** `intelligence_engine/cheapest/cheapest_by_brand.py`
- **Reply:** `"Cheapest Tastic 10kg rice: R139 at Checkers."`

### Flow 3 — Switch-and-Save
- **User:** Sends their shopping list
- **Pipeline:** `intelligence_engine/suggestions/switch_and_save.py`
- **Reply:** `"Switch Allsome → Spekko and save R12."`

### Flow 4 — Receipt Intelligence
- **User:** Sends a photo of a till slip
- **Pipeline:** OCR → line-item parsing → fuzzy product matching → inflation analysis (`receipt_intelligence/`)
- **Reply:** `"Your rice price increased 10% since January."`

---

## End-to-End App User Flows (1–12)

| # | Flow | Summary |
| --- | --- | --- |
| 1 | **User Registration & Profile Setup** | Sign up with name, email, username, WhatsApp number, address, optional avatar, and consent/cookies/AI agreements. |
| 2 | **Create a Shopping List** | Start from scratch or duplicate an existing list (always loading the *latest* prices, never historical). Status = `OPEN`. |
| 3 | **Add Items to List** | Search catalogue or add custom items with quantity, unit size, and auto-filled estimated price. |
| 4 | **Add Stores for Comparison** | Pick stores (Pick n Pay, Checkers, Spar, etc.) to calculate per-store basket totals and highlight savings. |
| 5 | **Compare Stores & Choose Strategy** | Choose *Shop at One Store* or *Optimize Across Stores*. |
| 6 | **Split List Across Stores** *(optional)* | Accept or adjust the system's store split to generate linked store sublists. |
| 7 | **Assign Family Members** *(optional)* | Assign consenting family members to stores/sublists and notify them. |
| 8 | **Shopping Mode** | Track items in-store (*Found*, *Not found*, *Replaced*) and override shelf prices live. |
| 9 | **Upload Receipt & AI Processing** | Extract store, date, items, prices, and discounts; review & confirm; update attached list, product DB, and all `OPEN` lists (never `CLOSED`). |
| 10 | **Close List Logic** | Review actual total, savings, and stores used; set status = `CLOSED` and lock items permanently for history. |
| 11 | **Create New List (Scratch or Duplicate)** | Duplicate past trips cleanly using freshly updated product prices. |
| 12 | **Rewards Flow** | Award points for receipts, completed lists, and new products; track balance and history (future redemption). |

---

## Architecture & Data Loop

```mermaid
flowchart LR
    S["Retail Scrapers (Shoprite, Checkers, PnP, PDFs, Images)"] --> C["Cleaning & Unit Normalisation"]
    C --> DB["Product & Price Database (data/clean/)"]
    DB --> IE["Intelligence Engine (Cheapest, Switch & Save, Combos, Nutrition)"]
    IE --> U["Mobile App & WhatsApp Bot"]
    U --> R["Receipt Upload (OCR + Parsing + Matching)"]
    R -->|"Overrides scraped prices"| DB
    R --> I["Insights (Personal Inflation & Discounts)"]
    I --> U
```

---

## Repository Structure

```text
trolleylogic/
│
├── scrapers/
│   ├── shoprite/
│   │   ├── shoprite_scraper.py
│   │   ├── parser.py
│   │   └── README.md
│   ├── checkers/
│   │   ├── checkers_scraper.py
│   │   ├── parser.py
│   │   └── README.md
│   ├── pnp/
│   │   ├── pnp_scraper.py
│   │   ├── parser.py
│   │   └── README.md
│   ├── pdf/
│   │   ├── pdf_scraper.py
│   │   └── README.md
│   ├── images/
│   │   ├── image_ocr.py
│   │   └── README.md
│   ├── combos/
│   │   ├── combo_detector.py
│   │   └── README.md
│   └── utils/
│       ├── request_helpers.py
│       ├── text_cleaning.py
│       ├── unit_normaliser.py
│       └── logger.py
│
├── receipt_intelligence/
│   ├── ocr/
│   │   ├── receipt_ocr.py
│   │   └── text_cleaning.py
│   ├── parsing/
│   │   ├── line_item_parser.py
│   │   ├── store_detector.py
│   │   └── discount_detector.py
│   ├── matching/
│   │   ├── product_matcher.py
│   │   └── fuzzy_matching.py
│   ├── insights/
│   │   ├── personal_inflation.py
│   │   ├── discount_analysis.py
│   │   └── receipt_insights.py
│   └── README.md
│
├── intelligence_engine/
│   ├── cheapest/
│   │   ├── cheapest_any_brand.py
│   │   ├── cheapest_by_brand.py
│   │   └── unit_price_calculator.py
│   ├── suggestions/
│   │   ├── switch_and_save.py
│   │   ├── combo_suggestions.py
│   │   └── brand_switching.py
│   ├── nutrition/
│   │   ├── nutrition_lookup.py
│   │   └── nutrition_value_engine.py
│   └── README.md
│
├── data/
│   ├── raw/
│   │   ├── shoprite_raw.json
│   │   ├── checkers_raw.json
│   │   ├── pnp_raw.json
│   │   ├── specials_raw.json
│   │   └── flyers_raw.json
│   ├── clean/
│   │   ├── products_clean.json
│   │   ├── combos_clean.json
│   │   └── unit_prices.json
│   ├── receipts/
│   │   ├── receipt_data.json
│   │   └── normalised_receipts.json
│   └── insights/
│       ├── personal_inflation.json
│       ├── discount_analysis.json
│       └── suggestions.json
│
├── docs/
│   ├── data_model.md
│   ├── scrapers_overview.md
│   ├── receipt_intelligence_overview.md
│   ├── intelligence_engine_overview.md
│   └── roadmap_phase_1.md
│
├── tests/
│   ├── test_scrapers.py
│   ├── test_receipt_intelligence.py
│   ├── test_intelligence_engine.py
│   └── fixtures/
│       ├── sample_receipts/
│       └── sample_pdfs/
│
├── scripts/
│   ├── run_all_scrapers.py
│   ├── generate_daily_deals.py
│   ├── generate_cheapest_items.py
│   └── generate_combo_alerts.py
│
├── requirements.txt
└── README.md
```

---

## Getting Started

```bash
# 1. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the interactive local app (opens http://127.0.0.1:8000)
python app.py

# 4. Run scrapers and generate intelligence outputs
python scripts/run_all_scrapers.py
python scripts/generate_daily_deals.py
python scripts/generate_cheapest_items.py
python scripts/generate_combo_alerts.py

# 5. Run tests
pytest -v
```

> Detailed component documentation lives in `docs/` (`data_model.md`, `scrapers_overview.md`, `receipt_intelligence_overview.md`, `intelligence_engine_overview.md`, and `roadmap_phase_1.md`).

---

## Target Users

- **Primary:** Families shopping together, budget-conscious households, students and young adults, price-sensitive shoppers, and multi-store shoppers.
- **Secondary:** Retail analysts, small businesses, deal hunters, and loyalty programme users.

---

## Success Metrics

- **User:** Active users, lists created, receipts uploaded, family groups created.
- **Financial:** Savings per user, rewards redeemed, retailer partnerships.
- **Data:** Products in database, price accuracy, store coverage.

---

## Constraints & Assumptions

- Direct retailer integrations may require formal partnerships.
- Web scraping depends on changing retailer site structures.
- Receipt OCR accuracy depends on photo quality.
- Users must explicitly consent before sharing receipt data (and participating in family groups).
- Rewards redemption requires a sustainable funding model.

---

## Roadmap & Future Opportunities

- **1–3 Year Vision:** Evolve into South Africa's go-to national price intelligence platform, crowdsourced real-time price database, shopping automation engine, rewards ecosystem, and multi-store cart builder.
- **Planned Capabilities:**
  - AI-powered *"best shopping plan"* generator
  - Predictive household budgeting & price-drop alerts
  - Loyalty card integrations & retailer dashboards
  - Bulk-buying recommendations
  - Meal planning with automatic shopping-list generation

---

## License

See [LICENSE](../LICENSE) for details.
