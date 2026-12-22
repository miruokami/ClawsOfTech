"""Run all configured TrolleyLogic retail scrapers."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scrapers.utils.logger import get_logger

logger = get_logger(__name__)


def main() -> None:
    logger.info("Scraper runner scaffold ready. Implement live fetchers in scrapers/ before scheduling.")


if __name__ == "__main__":
    main()
