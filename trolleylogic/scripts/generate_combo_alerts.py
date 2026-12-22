"""Generate combo alert summaries from ``data/clean/combos_clean.json``."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    combos_path = ROOT / "data" / "clean" / "combos_clean.json"
    combos = json.loads(combos_path.read_text(encoding="utf-8"))
    print(f"Loaded {len(combos)} combo alert(s).")


if __name__ == "__main__":
    main()
