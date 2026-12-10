"""Combined permissive PDF extraction adapter for PROVENYXIS."""

from __future__ import annotations

import io
import os


def _ocr_image(image):
    import pytesseract

    configured = os.getenv("PROVENYXIS_TESSERACT_CMD")
    if configured:
        pytesseract.pytesseract.tesseract_cmd = configured
    elif os.path.exists(r"C:\Program Files\Tesseract-OCR\tesseract.exe"):
        pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    words = [value for value in data["text"] if value.strip()]
    confidence = [float(value) for value in data["conf"] if float(value) >= 0]
    return " ".join(words).strip(), {
        "ocr_words": len(words),
        "ocr_confidence": round(sum(confidence) / len(confidence), 2) if confidence else None,
    }


def extract_pdf(payload: bytes) -> tuple[str, str, dict]:
    """Extract native text/layout and use raster OCR only for empty pages."""
    import pdfplumber
    import pypdf
    import pypdfium2
    reader = pypdf.PdfReader(io.BytesIO(payload))
    pdfium = pypdfium2.PdfDocument(payload)
    pages = []
    ocr_pages = 0
    word_boxes = 0
    table_count = 0
    confidence = []
    try:
        with pdfplumber.open(io.BytesIO(payload)) as document:
            for number, page in enumerate(document.pages, 1):
                words = page.extract_words(use_text_flow=True) or []
                native = page.extract_text(x_tolerance=2, y_tolerance=3) or ""
                tables = page.extract_tables() or []
                word_boxes += len(words)
                table_count += len(tables)
                if native.strip():
                    pages.append(f"[page {number}]\n{native.strip()}")
                    continue
                bitmap = pdfium[number - 1].render(scale=2)
                try:
                    image = bitmap.to_pil().convert("RGB")
                    text, metadata = _ocr_image(image)
                finally:
                    bitmap.close()
                ocr_pages += 1
                if metadata["ocr_confidence"] is not None:
                    confidence.append(metadata["ocr_confidence"])
                pages.append(f"[page {number}]\n{text}")
    finally:
        pdfium.close()
    method = "ocr-pdf" if ocr_pages else "native-pdf"
    metadata = {
        "pages": len(reader.pages),
        "ocr_pages": ocr_pages,
        "word_boxes": word_boxes,
        "tables": table_count,
        "pdf_engine": "pypdf+pdfplumber+pypdfium2+tesseract",
    }
    if confidence:
        metadata["ocr_confidence"] = round(sum(confidence) / len(confidence), 2)
    return "\n\n".join(pages), method, metadata
