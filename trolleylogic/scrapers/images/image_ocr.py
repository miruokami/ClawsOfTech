"""OCR helper for promotional images and WhatsApp flyer screenshots."""

from __future__ import annotations

from pathlib import Path


def extract_text_from_image(image_path: str | Path) -> str:
    """Run OCR on a promotional image and return raw extracted text.

    TODO: Wire up Tesseract (`pytesseract`) or a cloud vision OCR backend.
    """
    raise NotImplementedError(f"Image OCR is not implemented yet for {image_path!r}.")
