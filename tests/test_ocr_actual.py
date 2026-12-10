import io
import os

import pytest

from provenyxis.extract import extract_bytes


def _fixture_image(rotation=0, noisy=False):
    Image = pytest.importorskip("PIL.Image")
    ImageDraw = pytest.importorskip("PIL.ImageDraw")
    ImageFont = pytest.importorskip("PIL.ImageFont")
    image = Image.new("RGB", (1400, 240), "white")
    draw = ImageDraw.Draw(image)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 56)
    except OSError:
        font = ImageFont.load_default()
    draw.text((40, 70), "PROVENYXIS budget variance 127500", fill="black", font=font)
    if noisy:
        noise = Image.effect_noise(image.size, 18).convert("RGB")
        image = Image.blend(image, noise, 0.12)
    if rotation:
        image = image.rotate(rotation, expand=True, fillcolor="white")
    return image


def _payload(image, extension):
    buffer = io.BytesIO()
    image.save(buffer, format=extension)
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("extension", "rotation", "noisy"),
    [("PNG", 0, False), ("JPEG", 0, False), ("PNG", 3, False), ("PNG", 0, True)],
)
def test_actual_ocr_image_variants(extension, rotation, noisy):
    pytest.importorskip("pytesseract")
    if not os.path.exists(r"C:\Program Files\Tesseract-OCR\tesseract.exe"):
        pytest.skip("Tesseract executable unavailable")
    payload = _payload(_fixture_image(rotation, noisy), extension)
    text, method, metadata = extract_bytes("scan." + extension.lower(), payload)
    normalized = text.lower()
    assert method == "ocr-image"
    assert "provenyxis" in normalized and "variance" in normalized
    assert metadata["ocr_words"] >= 3
    assert metadata["ocr_confidence"] is not None


def test_actual_ocr_scanned_and_mixed_pdf():
    fitz = pytest.importorskip("fitz")
    pytest.importorskip("pytesseract")
    if not os.path.exists(r"C:\Program Files\Tesseract-OCR\tesseract.exe"):
        pytest.skip("Tesseract executable unavailable")
    image = _fixture_image()
    image_payload = _payload(image, "PNG")
    scanned = fitz.open()
    page = scanned.new_page(width=1400, height=240)
    page.insert_image(page.rect, stream=image_payload)
    scanned_payload = scanned.tobytes()
    text, method, metadata = extract_bytes("scanned.pdf", scanned_payload)
    assert method == "ocr-pdf"
    assert "provenyxis" in text.lower()
    assert metadata["ocr_pages"] == 1

    mixed = fitz.open()
    native_page = mixed.new_page()
    native_page.insert_text((72, 72), "Native page evidence")
    image_page = mixed.new_page(width=1400, height=240)
    image_page.insert_image(image_page.rect, stream=image_payload)
    mixed_text, mixed_method, mixed_metadata = extract_bytes("mixed.pdf", mixed.tobytes())
    assert mixed_method == "ocr-pdf"
    assert "native page evidence" in mixed_text.lower()
    assert "provenyxis" in mixed_text.lower()
    assert mixed_metadata["ocr_pages"] == 1
