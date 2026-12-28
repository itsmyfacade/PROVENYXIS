from __future__ import annotations

import csv
import io
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

SUPPORTED = {
    ".txt", ".md", ".csv", ".pdf", ".xlsx", ".xls", ".pptx", ".ppt", ".docx", ".doc",
    ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp", ".rtf", ".odt", ".ods", ".odp",
}


def _xml_text(payload: bytes, member: str, prefix: str) -> str:
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        root = ElementTree.fromstring(archive.read(member))
    parts = []
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1] in {"t", "p", "h", "s"} and element.text:
            parts.append(element.text)
    return "\n".join(parts).strip()


def _convert_with_libreoffice(filename: str, payload: bytes) -> tuple[str, str, dict]:
    # On Windows, soffice.com is the console launcher and reliably returns
    # conversion diagnostics and exit codes.  The GUI launcher can return
    # before the conversion process has completed.
    executable = next(
        (
            candidate
            for candidate in (
                shutil.which("soffice.com"),
                shutil.which("soffice"),
                r"C:\Program Files\LibreOffice\program\soffice.com",
                r"C:\Program Files\LibreOffice\program\soffice.exe",
            )
            if candidate and Path(candidate).exists()
        ),
        None,
    )
    if not executable:
        raise RuntimeError(f"{Path(filename).suffix.lower()} extraction requires LibreOffice, which is not installed")
    with tempfile.TemporaryDirectory(prefix="provenyxis-office-") as temporary:
        source = Path(temporary) / Path(filename).name
        output = Path(temporary) / "converted"
        output.mkdir()
        source.write_bytes(payload)
        extension = source.suffix.lower()
        target_extension = {".xls": "csv", ".ppt": "pptx"}.get(extension, "txt")
        completed = subprocess.run(
            [executable, "--headless", "--convert-to", target_extension, "--outdir", str(output), str(source)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        converted = output / f"{source.stem}.{target_extension}"
        if completed.returncode != 0 or not converted.exists():
            detail = (completed.stderr or completed.stdout or "no conversion output").strip()
            raise RuntimeError(f"LibreOffice could not extract {source.name}: {detail}")
        if extension == ".ppt":
            text, _method, metadata = extract_bytes(converted.name, converted.read_bytes())
            return text, "libreoffice-pptx", {"converter": "LibreOffice", "source_format": extension, **metadata}
        text = converted.read_text(encoding="utf-8", errors="replace").strip()
        if not text:
            raise ValueError(f"LibreOffice extracted no text from {source.name}")
        return text, "libreoffice-text", {"converter": "LibreOffice", "source_format": source.suffix.lower()}


def _extract_rtf(payload: bytes) -> tuple[str, str, dict]:
    text = payload.decode("latin-1", errors="replace")
    text = re.sub(r"\\'[0-9a-fA-F]{2}", lambda match: bytes.fromhex(match.group()[2:]).decode("cp1252", errors="replace"), text)
    text = re.sub(r"\\[a-zA-Z]+\d* ?", "", text)
    text = re.sub(r"[{}]", "", text)
    text = re.sub(r"\\~|\\-|\\_", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise ValueError("RTF extraction produced no text")
    return text, "native-rtf", {}


def _extract_open_document(payload: bytes, extension: str) -> tuple[str, str, dict]:
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        root = ElementTree.fromstring(archive.read("content.xml"))
    paragraphs = []
    for element in root.iter():
        tag = element.tag.rsplit("}", 1)[-1]
        if tag in {"p", "h", "table-row"}:
            value = "".join(element.itertext()).strip()
            if value:
                paragraphs.append(value)
    if not paragraphs:
        raise ValueError(f"{extension} extraction produced no text")
    return "\n".join(paragraphs), f"native-{extension.lstrip('.')}", {"format": extension}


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
    if ext == ".rtf":
        return _extract_rtf(payload)
    if ext in {".odt", ".ods", ".odp"}:
        return _extract_open_document(payload, ext)
    if ext == ".docx":
        text = _xml_text(payload, "word/document.xml", ext)
        if not text:
            raise ValueError("DOCX extraction produced no text")
        return text, "native-docx", {"format": "docx"}
    if ext in {".doc", ".xls", ".ppt"}:
        return _convert_with_libreoffice(filename, payload)
    if ext == ".pdf":
        from .pdf_adapter import extract_pdf

        return extract_pdf(payload)
    if ext in {".xlsx", ".xls"}:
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
    if ext in {".pptx", ".ppt"}:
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
    image = Image.open(io.BytesIO(payload))
    # Pillow's vulnerable ImageMath mode-I divide/modulo path is not needed
    # for PROVENYXIS OCR. Reject that TIFF representation at the ingestion
    # boundary until Pillow publishes an upstream fix for CVE-2026-137940.
    if ext in {".tif", ".tiff"} and image.mode == "I":
        raise ValueError("TIFF mode-I images are not supported for safe OCR ingestion")
    image = image.convert("L")
    image = ImageOps.autocontrast(image)
    text, ocr_metadata = _ocr_text(image)
    if not text:
        raise ValueError("OCR produced no text")
    return text, "ocr-image", {"width": image.width, "height": image.height, **ocr_metadata}
