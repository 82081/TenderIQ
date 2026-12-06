
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps, ImageEnhance, ImageFilter


pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def extract_image_text(image_path: str) -> dict:
    """
    Extract text from images with orientation correction
    and image preprocessing.
    """

    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    try:
        with Image.open(path) as original:
            image = ImageOps.exif_transpose(original)
            image = image.convert("RGB")

            # Detect page orientation
            try:
                osd = pytesseract.image_to_osd(
                    image,
                    config="--psm 0"
                )

                rotation_line = next(
                    line for line in osd.splitlines()
                    if line.startswith("Rotate:")
                )

                rotation = int(rotation_line.split(":")[1].strip())

            except Exception:
                rotation = 0

            # Correct page orientation
            if rotation:
                image = image.rotate(
                    rotation,
                    expand=True
                )

            # Improve image quality
            image = ImageOps.grayscale(image)
            image = ImageOps.autocontrast(image)
            image = image.resize(
                (image.width * 2, image.height * 2),
                Image.Resampling.LANCZOS
            )
            image = ImageEnhance.Contrast(image).enhance(1.5)
            image = image.filter(ImageFilter.SHARPEN)

            # Extract text using page-layout analysis
            text = pytesseract.image_to_string(
                image,
                lang="eng",
                config="--oem 3 --psm 4"
            ).strip()

        return {
            "filename": path.name,
            "text": text,
            "character_count": len(text),
            "rotation_applied": rotation,
            "status": "success" if text else "no_text_detected",
        }

    except Exception as error:
        raise RuntimeError(
            f"OCR extraction failed: {error}"
        ) from error
