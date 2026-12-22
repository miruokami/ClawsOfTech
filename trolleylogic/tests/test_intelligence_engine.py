"""Unit and integration tests for intelligence_engine/ (Flows 1–3, unit pricing, split-store optimiser)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence_engine.cheapest.cheapest_any_brand import (
    find_cheapest_any_brand,
    find_top_cheapest,
    format_cheapest_any_brand_reply,
)
from intelligence_engine.cheapest.cheapest_by_brand import (
    detect_brand_in_query,
    find_cheapest_by_brand,
    format_cheapest_by_brand_reply,
)
from intelligence_engine.cheapest.unit_price_calculator import (
    calculate_unit_price,
    compute_effective_price,
    compute_unit_price_info,
    rank_by_unit_price,
)
from intelligence_engine.nutrition.nutrition_lookup import lookup_nutrition
from intelligence_engine.nutrition.nutrition_value_engine import (
    nutrient_per_rand,
    rank_by_nutrient_value,
)
from intelligence_engine.suggestions.combo_suggestions import suggest_combos_for_list
from intelligence_engine.suggestions.split_store_optimizer import (
    compare_stores,
    format_split_store_summary,
    optimize_split_store,
)
from intelligence_engine.suggestions.switch_and_save import (
    format_switch_and_save_reply,
    generate_switch_and_save,
)
from intelligence_engine.whatsapp_router import route_whatsapp_query

CATALOGUE = [
    {"id": "r_spekko_10", "brand": "Spekko", "name": "Spekko 10kg rice", "category": "rice", "size": "10kg", "store": "Shoprite", "price": 119.0},
    {"id": "r_allsome_10", "brand": "Allsome", "name": "Allsome 10kg rice", "category": "rice", "size": "10kg", "store": "Pick n Pay", "price": 131.0},
    {"id": "r_tastic_10_chk", "brand": "Tastic", "name": "Tastic 10kg rice", "category": "rice", "size": "10kg", "store": "Checkers", "price": 139.0},
    {"id": "r_tastic_10_pnp", "brand": "Tastic", "name": "Tastic 10kg rice", "category": "rice", "size": "10kg", "store": "Pick n Pay", "price": 149.0},
    {"id": "r_tastic_2_chk", "brand": "Tastic", "name": "Tastic 2kg rice", "category": "rice", "size": "2kg", "store": "Checkers", "price": 40.0},
]

SPLIT_CATALOGUE = [
    {"id": "p_rice", "brand": "Spekko", "name": "Spekko 10kg rice", "category": "rice", "size": "10kg", "store": "Shoprite", "price": 119.0},
    {"id": "p_rice", "brand": "Spekko", "name": "Spekko 10kg rice", "category": "rice", "size": "10kg", "store": "Checkers", "price": 135.0},
    {"id": "p_rice", "brand": "Spekko", "name": "Spekko 10kg rice", "category": "rice", "size": "10kg", "store": "Pick n Pay", "price": 129.0},
    {"id": "p_milk", "brand": "Clover", "name": "Clover 2L milk", "category": "dairy", "size": "2L", "store": "Shoprite", "price": 38.0},
    {"id": "p_milk", "brand": "Clover", "name": "Clover 2L milk", "category": "dairy", "size": "2L", "store": "Checkers", "price": 32.0},
    {"id": "p_milk", "brand": "Clover", "name": "Clover 2L milk", "category": "dairy", "size": "2L", "store": "Pick n Pay", "price": 35.0},
    {"id": "p_oil", "brand": "Sunfoil", "name": "Sunfoil 2L oil", "category": "oil", "size": "2L", "store": "Shoprite", "price": 75.0},
    {"id": "p_oil", "brand": "Sunfoil", "name": "Sunfoil 2L oil", "category": "oil", "size": "2L", "store": "Checkers", "price": 72.0},
    {"id": "p_oil", "brand": "Sunfoil", "name": "Sunfoil 2L oil", "category": "oil", "size": "2L", "store": "Pick n Pay", "price": 64.0},
]


def test_cheapest_flows_and_promo_pricing() -> None:
    cheapest = find_cheapest_any_brand("10kg rice", CATALOGUE)
    assert cheapest is not None
    assert cheapest["brand"] == "Spekko"
    assert cheapest["effective_price"] == 119.0
    assert format_cheapest_any_brand_reply("10kg rice", cheapest).startswith(
        "Cheapest 10kg rice today: Spekko — R119 at Shoprite."
    )

    tastic = find_cheapest_by_brand("Tastic", "10kg rice", CATALOGUE)
    assert tastic is not None
    assert tastic["store"] == "Checkers"
    assert tastic["effective_price"] == 139.0
    assert format_cheapest_by_brand_reply("Tastic", "10kg rice", tastic) == (
        "Cheapest Tastic 10kg rice: R139 at Checkers."
    )

    # Promo price wins over regular shelf price.
    promo_catalogue = CATALOGUE + [
        {"brand": "NoName", "name": "NoName 10kg rice", "category": "rice", "size": "10kg", "store": "Pick n Pay", "price": 140.0, "promo_price": 109.0},
    ]
    promo_best = find_cheapest_any_brand("10 kg rice", promo_catalogue)
    assert promo_best is not None
    assert promo_best["brand"] == "NoName"
    assert promo_best["is_promo"] is True
    assert "on promo" in format_cheapest_any_brand_reply("10kg rice", promo_best)

    # Top-N returns ordered offers.
    top_two = find_top_cheapest("10kg rice", CATALOGUE, limit=2)
    assert [o["brand"] for o in top_two] == ["Spekko", "Allsome"]


def test_store_prices_map_expansion_and_brand_detection() -> None:
    nested = [
        {
            "id": "p_tastic",
            "brand": "Tastic",
            "name": "Tastic 10kg rice",
            "size": "10kg",
            "store_prices": {
                "Shoprite": {"price": 145.0},
                "Checkers": {"price": 150.0, "promo_price": 135.0},
            },
        }
    ]
    assert detect_brand_in_query("Tastic 10kg rice", nested) == ("Tastic", "10kg rice")
    best = find_cheapest_by_brand("Tastic", "10kg rice", nested)
    assert best is not None
    assert best["store"] == "Checkers"
    assert best["effective_price"] == 135.0


def test_unit_price_helpers_and_ranking() -> None:
    assert calculate_unit_price(119.0, 10000.0, per=1000.0) == 11.9
    assert compute_effective_price({"price": 120.0, "promo_price": 99.0}) == 99.0

    info = compute_unit_price_info(CATALOGUE[0])
    assert info is not None
    assert info["unit_price"] == 11.9
    assert info["unit_label"] == "R/kg"

    ranked = rank_by_unit_price(CATALOGUE, base_unit="g")
    # 10kg Spekko (R11.90/kg) beats 2kg Tastic (R20.00/kg).
    assert ranked[0]["brand"] == "Spekko"
    assert ranked[-1]["size"] == "2kg"


def test_switch_and_save_cross_size_and_combos() -> None:
    shopping_list = [{**CATALOGUE[1], "quantity": 2}]  # 2 x Allsome R131
    suggestions = generate_switch_and_save(shopping_list, CATALOGUE)
    assert len(suggestions) == 1
    assert suggestions[0]["to_brand"] == "Spekko"
    assert suggestions[0]["savings"] == 12.0
    assert suggestions[0]["total_savings"] == 24.0
    assert format_switch_and_save_reply(suggestions) == "Switch Allsome → Spekko and save R24."

    # Cross-size unit-price switch: 2kg Tastic (R20/kg) -> 10kg Spekko (R11.90/kg).
    small_pack = [{"brand": "Tastic", "name": "Tastic 2kg rice", "category": "rice", "size": "2kg", "price": 40.0}]
    cross = generate_switch_and_save(small_pack, CATALOGUE, allow_different_size=True)
    assert len(cross) == 1
    assert cross[0]["comparison_basis"] == "unit_price"
    assert cross[0]["to_brand"] == "Spekko"

    combos = [
        {"name": "10kg rice + 2L oil combo", "price": 199.0, "regular_total": 225.0},
        {"name": "Allsome 10kg rice promo", "price": 125.0, "regular_total": 131.0},
    ]
    matched_combos = suggest_combos_for_list(shopping_list, combos)
    assert len(matched_combos) == 2
    assert matched_combos[0]["combo_savings"] == 26.0


def test_split_store_optimizer_and_max_stores() -> None:
    shopping_list = [
        {"product_id": "p_rice", "name": "Spekko 10kg rice", "quantity": 1},
        {"product_id": "p_milk", "name": "Clover 2L milk", "quantity": 2},
        {"product_id": "p_oil", "name": "Sunfoil 2L oil", "quantity": 1},
    ]
    comparison = compare_stores(shopping_list, SPLIT_CATALOGUE)
    # Totals: Shoprite = 119 + 76 + 75 = 270; Checkers = 135 + 64 + 72 = 271; PnP = 129 + 70 + 64 = 263
    assert comparison["cheapest_complete_store"] == "Pick n Pay"
    assert comparison["cheapest_complete_total"] == 263.0

    # Unrestricted split: Rice@Shoprite (119) + 2xMilk@Checkers (64) + Oil@PnP (64) = 247 (save R16)
    opt = optimize_split_store(shopping_list, SPLIT_CATALOGUE, parent_list_id="list_main")
    assert opt["recommended_strategy"] == "split_store"
    assert opt["split_total"] == 247.0
    assert opt["savings_vs_single_store"] == 16.0
    assert set(opt["stores_used"]) == {"Shoprite", "Checkers", "Pick n Pay"}
    assert opt["sublists"]["Checkers"]["parent_list_id"] == "list_main"

    summary_text = format_split_store_summary(opt)
    assert "R247" in summary_text
    assert "save R16" in summary_text

    # Capped at max_stores=2: Shoprite (119+76=195) + PnP (64) = 259 vs Checkers (64) + Shoprite (119+75=194) = 258
    # Actually Shoprite (119) + PnP (70+64=134) = 253!
    opt_two = optimize_split_store(shopping_list, SPLIT_CATALOGUE, max_stores=2)
    assert len(opt_two["stores_used"]) == 2
    assert opt_two["split_total"] == 253.0
    assert opt_two["savings_vs_single_store"] == 10.0


def test_whatsapp_router_flows_1_to_3() -> None:
    combos = [{"name": "10kg rice + 2L oil combo", "price": 199.0, "regular_total": 220.0}]

    # Flow 1
    f1 = route_whatsapp_query("10kg rice", CATALOGUE)
    assert f1["flow"] == "flow_1_cheapest_any_brand"
    assert "Spekko" in f1["reply"]
    assert "R119" in f1["reply"]

    # Flow 2
    f2 = route_whatsapp_query("Tastic 10kg rice", CATALOGUE)
    assert f2["flow"] == "flow_2_brand_specific"
    assert f2["reply"] == "Cheapest Tastic 10kg rice: R139 at Checkers."

    # Flow 3
    f3 = route_whatsapp_query("Allsome 10kg rice\nTastic 10kg rice", CATALOGUE, combos=combos)
    assert f3["flow"] == "flow_3_switch_and_save"
    assert "Switch Allsome → Spekko and save R12." in f3["reply"]
    assert "Switch Tastic → Spekko and save R20." in f3["reply"]
    assert "Total potential savings: R32." in f3["reply"]
    assert "Combo alert:" in f3["reply"]


def test_nutrition_helpers_and_ranking() -> None:
    index = {
        "eggs 18 pack": {"protein_g": 110.0},
        "lentils 500g": {"protein_g": 125.0},
    }
    entry = lookup_nutrition("Eggs 18 pack", index)
    assert entry is not None
    assert nutrient_per_rand(entry["protein_g"], 55.0) == 2.0

    products = [
        {"name": "Eggs 18 pack", "price": 55.0},
        {"name": "Lentils 500g", "price": 25.0},
    ]
    ranked = rank_by_nutrient_value(products, index, nutrient="protein_g")
    assert ranked[0]["name"] == "Lentils 500g"
    assert ranked[0]["nutrient_per_rand"] == 5.0
