import os
import sys
import tempfile
from io import BytesIO
from typing import Optional

import pytesseract
from pdf2image import convert_from_path
from PIL import Image

# === Tesseract configuration ===
if sys.platform == "win32":
    TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(TESSERACT_PATH):
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
    else:
        print("Warning: Tesseract not found. OCR may fail")
else:
    pass



# === Poppler configuration ===
if sys.platform == "win32":
    POPPLER_PATH = r"D:\Downloads\Release-26.02.0-0\poppler-26.02.0\Library\bin"
    if not os.path.exists(POPPLER_PATH):
        print(f"Warning: Poppler path not found: {POPPLER_PATH}. Trying without poppler_path.")
        POPPLER_PATH = None  
else:
    POPPLER_PATH = None # use system PATH


def is_pdf_scanned(content: bytes, threshold: int = 100) -> bool:
    """Deteksi apakah PDF scan (tidak ada teks)."""
    from app.services.document_processor import extract_pdf
    text = extract_pdf(content)
    return len(text.strip()) < threshold


def extract_text_from_image(image: Image.Image) -> str:
    """OCR dari satu gambar PIL."""
    return pytesseract.image_to_string(image, lang="eng+ind")


def ocr_pdf(content: bytes) -> Optional[str]:
    """
    Konversi PDF ke gambar, lalu OCR.
    Return teks gabungan dari semua halaman, atau None jika gagal.
    """
    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            images = convert_from_path(
                BytesIO(content),
                dpi=200,
                poppler_path=POPPLER_PATH,  
                output_folder=temp_dir,
            )
            all_text = []
            for img in images:
                text = extract_text_from_image(img)
                all_text.append(text)
            return "\n".join(all_text)
    except Exception as e:
        print(f"OCR failed: {e}")
        return None