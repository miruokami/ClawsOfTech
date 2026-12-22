"""Checkers product and specials scraper."""

from __future__ import annotations

from typing import Any

from scrapers.utils.logger import get_logger

STORE_NAME = "Checkers"
logger = get_logger(__name__)


def scrape_checkers(query: str | None = None) -> list[dict[str, Any]]:
    """Fetch raw product listings from Checkers.

    TODO: Implement storefront/API fetching while respecting robots.txt and rate limits.
    """
    logger.info("Checkers scraper scaffold invoked (query=%r)", query)
    raise NotImplementedError("Checkers scraper fetching is not implemented yet.")
