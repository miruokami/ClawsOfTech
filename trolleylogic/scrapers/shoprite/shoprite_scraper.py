"""Shoprite product and specials scraper."""

from __future__ import annotations

from typing import Any

from scrapers.utils.logger import get_logger

STORE_NAME = "Shoprite"
logger = get_logger(__name__)


def scrape_shoprite(query: str | None = None) -> list[dict[str, Any]]:
    """Fetch raw product listings from Shoprite.

    TODO: Implement storefront/API fetching while respecting robots.txt and rate limits.
    """
    logger.info("Shoprite scraper scaffold invoked (query=%r)", query)
    raise NotImplementedError("Shoprite scraper fetching is not implemented yet.")
