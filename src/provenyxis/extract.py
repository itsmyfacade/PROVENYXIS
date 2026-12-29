from __future__ import annotations

import csv
import io
import os
from pathlib import Path

SUPPORTED = {".txt", ".md", ".csv", ".pdf", ".xlsx", ".pptx", ".png", ".jpg", ".jpeg"}


def _ocr_text(image):
    import pytesseract

    configured = os.getenv("PROVENYXIS_TESSERACT_CMD")
    if configured:
        pytesseract.pytesseract.tesseract_cmd = configured
    elif Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe").exists():
        pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    words = [text for text in data["text"] if text.strip()]
    confidences = [float(value) for value in data["conf"] if float(value) >= 0]
    return " ".join(words).strip(), {
        "ocr_confidence": round(sum(confidences) / len(confidences), 2)
        if confidences
        else None,
        "ocr_words": len(words),
    }


def extract_bytes(filename: str, payload: bytes) -> tuple[str, str, dict]:
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED:
        raise ValueError(f"unsupported file type: {ext or 'none'}")
    if not payload:
        raise ValueError("empty document")
    if ext in {".txt", ".md"}:
        return payload.decode("utf-8", errors="strict"), "native", {}
    if ext == ".csv":
        rows = list(csv.reader(io.StringIO(payload.decode("utf-8", errors="strict"))))
        return "\n".join(" | ".join(row) for row in rows), "native", {"rows": len(rows)}
    if ext == ".pdf":
        from .pdf_adapter import extract_pdf

        return extract_pdf(payload)
    if ext == ".xlsx":
        try:
            import openpyxl
        except ImportError as exc:
            raise RuntimeError(
                "Excel extraction requires the documents extra: openpyxl"
            ) from exc
        wb = openpyxl.load_workbook(
            io.BytesIO(payload), read_only=True, data_only=False
        )
        blocks = []
        for ws in wb.worksheets:
            rows = [
                " | ".join("" if v is None else str(v) for v in row)
                for row in ws.iter_rows(values_only=True)
            ]
            blocks.append(f"[sheet {ws.title}]\n" + "\n".join(rows))
        return "\n\n".join(blocks), "native-xlsx", {"sheets": wb.sheetnames}
    if ext == ".pptx":
        try:
            from pptx import Presentation
        except ImportError as exc:
            raise RuntimeError(
                "PowerPoint extraction requires the documents extra: python-pptx"
            ) from exc
        prs = Presentation(io.BytesIO(payload))
        slides = []
        for n, slide in enumerate(prs.slides, 1):
            slides.append(
                f"[slide {n}]\n"
                + "\n".join(s.text for s in slide.shapes if hasattr(s, "text"))
            )
        return "\n\n".join(slides), "native-pptx", {"slides": len(prs.slides)}
    try:
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise RuntimeError("image OCR requires the documents extra") from exc
    image = Image.open(io.BytesIO(payload)).convert("L")
    image = ImageOps.autocontrast(image)
    text, ocr_metadata = _ocr_text(image)
    if not text:
        raise ValueError("OCR produced no text")
    return text, "ocr-image", {"width": image.width, "height": image.height, **ocr_metadata}
