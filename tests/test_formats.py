import io
import os
import shutil
import zipfile

import pytest

from provenyxis.extract import SUPPORTED, extract_bytes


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


def test_docx_rtf_and_open_document_extraction_are_local_and_structured():
    document_xml = b"<document xmlns='urn:word'><body><p>Appropriations research</p><p>Enacted funding 58000000 USD</p></body></document>"
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", document_xml)
    docx_text, docx_method, _ = extract_bytes("research.docx", buffer.getvalue())
    assert docx_method == "native-docx" and "58000000" in docx_text

    rtf_text, rtf_method, _ = extract_bytes("research.rtf", br"{\\rtf1\\ansi Appropriations research 58 million}")
    assert rtf_method == "native-rtf" and "Appropriations research" in rtf_text

    content = b"<office:document-content xmlns:office='urn:o' xmlns:text='urn:t'><text:body><text:p>NASA research</text:p><text:p>Emergency funding</text:p></text:body></office:document-content>"
    odt = io.BytesIO()
    with zipfile.ZipFile(odt, "w") as archive:
        archive.writestr("content.xml", content)
    odt_text, odt_method, _ = extract_bytes("research.odt", odt.getvalue())
    assert odt_method == "native-odt" and "Emergency funding" in odt_text


def test_supported_format_inventory_includes_declared_zero_cost_formats():
    assert {".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".rtf", ".odt", ".ods", ".odp", ".tiff", ".bmp", ".webp"}.issubset(SUPPORTED)


def test_ocr_requires_a_real_tesseract_engine():
    pytesseract = pytest.importorskip("pytesseract")
    executable = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if not shutil.which(pytesseract.pytesseract.tesseract_cmd) and os.path.exists(executable):
        pytesseract.pytesseract.tesseract_cmd = executable
    try:
        pytesseract.get_tesseract_version()
    except (OSError, RuntimeError) as exc:
        pytest.skip(f"Tesseract executable unavailable: {exc}")


def test_mode_i_tiff_is_rejected_before_ocr_preprocessing():
    Image = pytest.importorskip("PIL.Image")
    image = Image.new("I", (2, 2), -2147483648)
    buffer = io.BytesIO()
    image.save(buffer, format="TIFF")
    with pytest.raises(ValueError, match="mode-I"):
        extract_bytes("unsafe-mode-i.tiff", buffer.getvalue())
