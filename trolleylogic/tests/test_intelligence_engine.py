"""Unit tests for cheapest lookups, switch-and-save, combos, and nutrition value."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence_engine.cheapest.cheapest_any_brand import find_cheapest_any_brand
from intelligence_engine.cheapest.cheapest_by_brand import find_cheapest_by_brand
from intelligence_engine.cheapest.unit_price_calculator import calculate_unit_price
from intelligence_engine.nutrition.nutrition_lookup import lookup_nutrition
from intelligence_engine.nutrition.nutrition_value_engine import nutrient_per_rand
from intelligence_engine.suggestions.combo_suggestions import suggest_combos_for_list
from intelligence_engine.suggestions.switch_and_save import generate_switch_and_save

CATALOGUE = [
    {"brand": "Spekko", "name": "Spekko 10kg rice", "category": "rice", "size": "10kg", "store": "Shoprite", "price": 119.0},
    {"brand": "Allsome", "name": "Allsome 10kg rice", "category": "rice", "size": "10kg", "store": "Pick n Pay", "price": 131.0},
    {"brand": "Tastic", "name": "Tastic 10kg rice", "category": "rice", "size": "10kg", "store": "Checkers", "price": 139.0},
    {"brand": "Tastic", "name": "Tastic 10kg rice", "category": "rice", "size": "10kg", "store": "Pick n Pay", "price": 149.0},
]


def test_cheapest_flows() -> None:
    cheapest = find_cheapest_any_brand("10kg rice", CATALOGUE)
    assert cheapest is not None
    assert cheapest["brand"] == "Spekko"
    assert cheapest["price"] == 119.0

    tastic = find_cheapest_by_brand("Tastic", "10kg rice", CATALOGUE)
    assert tastic is not None
    assert tastic["store"] == "Checkers"
    assert tastic["price"] == 139.0

    assert calculate_unit_price(119.0, 10000.0, per=1000.0) == 11.9


def test_switch_and_save_and_combos() -> None:
    shopping_list = [CATALOGUE[1]]  # Allsome R131
    suggestions = generate_switch_and_save(shopping_list, CATALOGUE)
    assert len(suggestions) == 1
    assert suggestions[0]["to_brand"] == "Spekko"
    assert suggestions[0]["savings"] == 12.0

    combos = [{"name": "Allsome 10kg rice + 2L oil combo", "price": 199.0}]
    assert len(suggest_combos_for_list(shopping_list, combos)) == 1


def test_nutrition_helpers() -> None:
    index = {"eggs 18 pack": {"protein_g": 110.0}}
    entry = lookup_nutrition("Eggs 18 pack", index)
    assert entry is not None
    assert nutrient_per_rand(entry["protein_g"], 55.0) == 2.0
