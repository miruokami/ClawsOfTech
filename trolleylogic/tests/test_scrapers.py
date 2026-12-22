"""Unit tests for scraper parsers, cleaners, unit normaliser, and combo detector."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scrapers.checkers.parser import parse_checkers_item
from scrapers.combos.combo_detector import detect_combos, is_combo_deal
from scrapers.pnp.parser import parse_pnp_item
from scrapers.shoprite.parser import parse_shoprite_item
from scrapers.utils.text_cleaning import normalise_product_name, parse_zar_price
from scrapers.utils.unit_normaliser import normalise_size_label, parse_unit


def test_parse_zar_price_and_name_cleaning() -> None:
    assert parse_zar_price("Special: R 119.99 today") == 119.99
    assert parse_zar_price("R1,249.50") == 1249.50
    assert parse_zar_price("no price here") is None
    assert normalise_product_name("  Spekko   Rice 10kg - ") == "Spekko Rice 10kg"


def test_unit_normaliser() -> None:
    assert parse_unit("Spekko Long Grain Rice 10kg") == (10000.0, "g")
    assert parse_unit("Clover Milk 2L") == (2000.0, "ml")
    assert normalise_size_label("Tastic Rice 2.5 kg") == "2.5kg"
    assert normalise_size_label("Sunflower Oil 2000ml") == "2L"


def test_store_parsers() -> None:
    raw = {"brand": "Spekko", "name": " Spekko Rice 10kg ", "price": "R119.00"}
    assert parse_shoprite_item(raw)["store"] == "Shoprite"
    assert parse_checkers_item(raw)["size"] == "10kg"
    assert parse_pnp_item(raw)["price"] == 119.0


def test_combo_detector() -> None:
    assert is_combo_deal("2 for R50 Coke 2L")
    assert is_combo_deal("Weekend Braai Combo")
    assert not is_combo_deal("Spekko Rice 10kg")
    found = detect_combos([{"name": "2 for R50 Milk"}, {"name": "Bread 700g"}])
    assert len(found) == 1
