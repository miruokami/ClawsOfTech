"""Extract raw deal text and structured specials from retailer PDF catalogues."""

from __future__ import annotations

from pathlib import Path
from typing import Any


def extract_deals_from_pdf(pdf_path: str | Path) -> list[dict[str, Any]]:
    """Extract promotional items from a retailer PDF brochure.

    TODO: Wire up ``pdfplumber`` or ``pypdf`` to read pages and feed text/tables to parsers.
    """
    raise NotImplementedError(f"PDF extraction is not implemented yet for {pdf_path!r}.")
