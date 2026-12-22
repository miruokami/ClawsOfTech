"""HTTP request utilities with polite headers, retries, and timeouts."""

from __future__ import annotations

from typing import Any

DEFAULT_TIMEOUT_SECONDS = 20
DEFAULT_HEADERS = {
    "User-Agent": "TrolleyLogicBot/0.1 (+https://github.com/miruokami/ClawsOfTech)",
    "Accept-Language": "en-ZA,en;q=0.9",
}


def build_headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Return default request headers merged with any optional overrides."""
    headers = dict(DEFAULT_HEADERS)
    if extra:
        headers.update(extra)
    return headers


def fetch_url(url: str, timeout: int = DEFAULT_TIMEOUT_SECONDS, **kwargs: Any) -> Any:
    """Fetch a URL using ``requests`` (installed via ``requirements.txt``).

    TODO: Add retry/backoff strategy and rate limiting before running against live stores.
    """
    raise NotImplementedError(
        f"HTTP fetching is not wired yet for {url!r}. Install requirements and implement fetch_url()."
    )
