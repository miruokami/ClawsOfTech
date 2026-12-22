"""OCR entrypoint for user-uploaded South African till slips."""

from __future__ import annotations

from pathlib import Path

_IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def extract_receipt_text(file_path: str | Path) -> str:
    """Extract raw text from a receipt image or a UTF-8 text fixture.

    - ``.txt`` files are read directly so fixtures and tests run without Tesseract.
    - Image files use ``pytesseract`` + ``Pillow`` when installed.
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Receipt file not found: {path}")

    suffix = path.suffix.lower()
    if suffix == ".txt":
        return path.read_text(encoding="utf-8")

    if suffix not in _IMAGE_SUFFIXES:
        raise ValueError(f"Unsupported receipt file type: {suffix or '<none>'}")

    try:
        import pytesseract
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise RuntimeError(
            "Image OCR requires 'pytesseract' and 'Pillow' (plus the Tesseract system binary). "
            "Install dependencies from requirements.txt or pass a .txt OCR fixture."
        ) from exc

    with Image.open(path) as img:
        grayscale = ImageOps.grayscale(img)
        enhanced = ImageOps.autocontrast(grayscale)
        return str(pytesseract.image_to_string(enhanced))
