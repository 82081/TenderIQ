
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf

from backend.services.ocr_engine import extract_image_text


def extract_pdf_text(file_path: str) -> dict:
    """
    Extract text from digital and scanned PDF pages.

    Digital pages use PyMuPDF text extraction.
    Scanned pages use OCR with automatic orientation correction.
    """

    pdf_path = Path(file_path)

    if not pdf_path.exists():
        raise FileNotFoundError(
            f"PDF not found: {file_path}"
        )

    if pdf_path.suffix.lower() != ".pdf":
        raise ValueError(
            "Only PDF files are supported."
        )

    pages = []

    with pymupdf.open(pdf_path) as document:

        with TemporaryDirectory() as temp_dir:

            for page_number, page in enumerate(
                document,
                start=1
            ):

                # First attempt normal digital text extraction
                text = page.get_text("text").strip()

                extraction_method = "text"
                rotation_applied = 0

                # Use OCR when the page has insufficient digital text
                if len(text) < 30:

                    pixmap = page.get_pixmap(
                        matrix=pymupdf.Matrix(3, 3),
                        alpha=False
                    )

                    image_path = (
                        Path(temp_dir)
                        / f"page_{page_number}.png"
                    )

                    pixmap.save(str(image_path))

                    ocr_result = extract_image_text(
                        str(image_path)
                    )

                    text = ocr_result["text"]
                    extraction_method = "ocr"
                    rotation_applied = (
                        ocr_result["rotation_applied"]
                    )

                pages.append({
                    "page_number": page_number,
                    "text": text,
                    "extraction_method": extraction_method,
                    "rotation_applied": rotation_applied,
                    "character_count": len(text),
                })

    return {
        "filename": pdf_path.name,
        "total_pages": len(pages),
        "pages": pages,
    }
