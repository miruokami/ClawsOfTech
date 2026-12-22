"""Pick n Pay product and specials scraper."""

from __future__ import annotations

from typing import Any

from scrapers.utils.logger import get_logger

STORE_NAME = "Pick n Pay"
logger = get_logger(__name__)


def scrape_pnp(query: str | None = None) -> list[dict[str, Any]]:
    """Fetch raw product listings from Pick n Pay.

    TODO: Implement storefront/API fetching while respecting robots.txt and rate limits.
    """
    logger.info("Pick n Pay scraper scaffold invoked (query=%r)", query)
    raise NotImplementedError("Pick n Pay scraper fetching is not implemented yet.")
