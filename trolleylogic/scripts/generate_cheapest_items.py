"""Generate cheapest-item highlights from ``data/clean/products_clean.json``."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from intelligence_engine.cheapest.cheapest_any_brand import (
    find_cheapest_any_brand,
    format_cheapest_any_brand_reply,
)


def main() -> None:
    products_path = ROOT / "data" / "clean" / "products_clean.json"
    products = json.loads(products_path.read_text(encoding="utf-8"))
    result = find_cheapest_any_brand("10kg rice", products)
    if result is None:
        print("No clean products matched '10kg rice' yet.")
    else:
        print(format_cheapest_any_brand_reply("10kg rice", result))


if __name__ == "__main__":
    main()
