"""OCR entrypoint for user-uploaded South African till slips."""

from __future__ import annotations

from pathlib import Path


def extract_receipt_text(image_path: str | Path) -> str:
    """Run OCR on a receipt image and return raw extracted text.

    TODO: Integrate Tesseract / Vision API with skew correction and contrast enhancement.
    """
    raise NotImplementedError(f"Receipt OCR is not implemented yet for {image_path!r}.")
