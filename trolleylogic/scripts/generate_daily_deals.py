"""Generate daily specials summary from cleaned product and promo data."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    products_path = ROOT / "data" / "clean" / "products_clean.json"
    products = json.loads(products_path.read_text(encoding="utf-8"))
    deals = [item for item in products if item.get("promo_price") is not None]
    print(f"Found {len(deals)} daily deal(s) from {len(products)} clean product(s).")


if __name__ == "__main__":
    main()
