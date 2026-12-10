import io
import os
import shutil

import pytest

from provenyxis.extract import extract_bytes


def test_pdf_extraction_preserves_page_marker():
    fitz = pytest.importorskip("fitz")
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Budget total 120000")
    payload = document.tobytes()
    text, method, metadata = extract_bytes("budget.pdf", payload)
    assert method == "native-pdf"
    assert metadata["pages"] == 1
    assert "[page 1]" in text and "120000" in text


def test_excel_extraction_preserves_sheet_identity_and_values():
    openpyxl = pytest.importorskip("openpyxl")
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Forecast"
    sheet["A1"] = "Actual"
    sheet["B1"] = 105000
    buffer = io.BytesIO()
    workbook.save(buffer)
    text, method, metadata = extract_bytes("forecast.xlsx", buffer.getvalue())
    assert method == "native-xlsx"
    assert metadata["sheets"] == ["Forecast"]
    assert "Forecast" in text and "105000" in text


def test_powerpoint_extraction_preserves_slide_identity():
    pptx = pytest.importorskip("pptx")
    presentation = pptx.Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[5])
    slide.shapes.title.text = "Project status"
    buffer = io.BytesIO()
    presentation.save(buffer)
    text, method, metadata = extract_bytes("status.pptx", buffer.getvalue())
    assert method == "native-pptx"
    assert metadata["slides"] == 1
    assert "[slide 1]" in text and "Project status" in text


def test_ocr_requires_a_real_tesseract_engine():
    pytesseract = pytest.importorskip("pytesseract")
    executable = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if not shutil.which(pytesseract.pytesseract.tesseract_cmd) and os.path.exists(executable):
        pytesseract.pytesseract.tesseract_cmd = executable
    try:
        pytesseract.get_tesseract_version()
    except (OSError, RuntimeError) as exc:
        pytest.skip(f"Tesseract executable unavailable: {exc}")
