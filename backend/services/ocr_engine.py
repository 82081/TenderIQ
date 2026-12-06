from pathlib import Path
import shutil
import pytesseract
from PIL import Image, ImageOps, ImageEnhance, ImageFilter

# Detect Tesseract on Windows or Linux
tesseract_path = shutil.which("tesseract")

if not tesseract_path:
    windows_path = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")
    if windows_path.exists():
        tesseract_path = str(windows_path)

if tesseract_path:
    pytesseract.pytesseract.tesseract_cmd = tesseract_path


def extract_image_text(image_path: str) -> dict:
    path = Path(image_path)

    if not path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    try:
        with Image.open(path) as original:
            image = ImageOps.exif_transpose(original).convert("RGB")

            try:
                osd = pytesseract.image_to_osd(image, config="--psm 0")
                rotation_line = next(
                    line for line in osd.splitlines()
                    if line.startswith("Rotate:")
                )
                rotation = int(rotation_line.split(":")[1].strip())
            except Exception:
                rotation = 0

            if rotation:
                image = image.rotate(rotation, expand=True)

            image = ImageOps.grayscale(image)
            image = ImageOps.autocontrast(image)
            image = image.resize(
                (image.width * 2, image.height * 2),
                Image.Resampling.LANCZOS
            )
            image = ImageEnhance.Contrast(image).enhance(1.5)
            image = image.filter(ImageFilter.SHARPEN)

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
