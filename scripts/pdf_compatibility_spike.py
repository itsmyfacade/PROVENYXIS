"""Compare candidate PDF engines without changing the production extractor."""

from __future__ import annotations

import io
import tempfile
import time
from pathlib import Path

import fitz
from PIL import Image, ImageDraw


def fixture() -> bytes:
    image = Image.new("RGB", (900, 180), "white")
    ImageDraw.Draw(image).text((40, 70), "Scanned contract renewal 2027", fill="black")
    image_buffer = io.BytesIO()
    image.save(image_buffer, format="PNG")
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Native budget report\nBudget total 127500")
    page.insert_text((72, 130), "Table: Department | Actual | Forecast")
    page = document.new_page(width=900, height=180)
    page.insert_image(page.rect, stream=image_buffer.getvalue())
    return document.tobytes()


def main():
    payload = fixture()
    with tempfile.TemporaryDirectory(prefix="provenyxis-pdf-spike-") as directory:
        path = Path(directory) / "mixed.pdf"
        path.write_bytes(payload)
        results = {}

        import pypdf

        started = time.perf_counter()
        reader = pypdf.PdfReader(str(path))
        results["pypdf"] = {
            "seconds": round(time.perf_counter() - started, 4),
            "pages": len(reader.pages),
            "text": "\n".join(page.extract_text() or "" for page in reader.pages),
            "page_boundaries": len(reader.pages),
            "bbox_support": False,
            "table_support": False,
        }

        import pdfplumber

        started = time.perf_counter()
        with pdfplumber.open(str(path)) as document:
            words = document.pages[0].extract_words()
            results["pdfplumber"] = {
                "seconds": round(time.perf_counter() - started, 4),
                "pages": len(document.pages),
                "text": "\n".join(page.extract_text() or "" for page in document.pages),
                "word_boxes": len(words),
                "bbox_support": bool(words),
                "table_support": True,
            }

        import pypdfium2

        started = time.perf_counter()
        document = pypdfium2.PdfDocument(str(path))
        try:
            bitmap = document[0].render(scale=1)
            results["pypdfium2"] = {
                "seconds": round(time.perf_counter() - started, 4),
                "pages": len(document),
                "render_size": [bitmap.width, bitmap.height],
                "text_extraction": False,
                "rendering": True,
            }
        finally:
            bitmap.close()
            document.close()
        print(results)


if __name__ == "__main__":
    main()
