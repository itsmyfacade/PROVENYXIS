from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parents[1]
OUT = ROOT / "data" / "synthetic" / "multiformat-v2"


def scan_image(index: int, extension="png"):
    image = Image.new("RGB", (900, 450), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 40), f"PROVENYXIS SCANNED RECORD {index}", fill="black")
    draw.text((40, 100), f"Project Project-{index % 50:02d}", fill="black")
    draw.text((40, 160), f"Approved budget {100000 + index * 125}", fill="black")
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG" if extension == "jpg" else "PNG")
    return buffer.getvalue()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    records = []
    index = 0

    def add(filename, fmt, locations):
        nonlocal index
        records.append(
            {
                "document_id": f"mf-{index:04d}",
                "filename": filename,
                "format": fmt,
                "source_locations": locations,
            }
        )
        index += 1

    for local in range(450):
        import fitz

        path = OUT / f"native-{local:04d}.pdf"
        document = fitz.open()
        page = document.new_page()
        page.insert_text(
            (72, 72), f"Native financial report {local}; budget {100000 + local * 125}"
        )
        document.save(path)
        add(path.name, "pdf-native", [{"page": 1}])
    for local in range(300):
        import openpyxl

        path = OUT / f"workbook-{local:04d}.xlsx"
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.title = "Forecast"
        sheet["A1"] = "Budget"
        sheet["B1"] = 100000 + local * 125
        sheet["A2"] = "Actual"
        sheet["B2"] = 95000 + local * 125
        sheet["A3"] = "Variance"
        sheet["B3"] = "=B2-B1"
        workbook.save(path)
        add(path.name, "xlsx", [{"sheet_name": "Forecast", "cell_range": "A1:B3"}])
    for local in range(225):
        from pptx import Presentation

        path = OUT / f"presentation-{local:04d}.pptx"
        presentation = Presentation()
        slide = presentation.slides.add_slide(presentation.slide_layouts[5])
        slide.shapes.title.text = f"Project status {local}"
        box = slide.shapes.add_textbox(72000, 1200000, 6000000, 1200000)
        box.text_frame.text = (
            f"Forecast and contract review for Project-{local % 50:02d}"
        )
        presentation.save(path)
        add(path.name, "pptx", [{"slide_number": 1}])
    for local in range(225):
        import fitz

        path = OUT / f"scanned-{local:04d}.pdf"
        document = fitz.open()
        page = document.new_page(width=900, height=450)
        page.insert_image(page.rect, stream=scan_image(local))
        document.save(path)
        add(path.name, "pdf-scanned", [{"page": 1, "ocr_required": True}])
    for local in range(150):
        extension = "jpg" if local % 2 else "png"
        path = OUT / f"scan-{local:04d}.{extension}"
        path.write_bytes(scan_image(local, extension))
        add(path.name, f"image-{extension}", [{"ocr_required": True}])
    for local in range(100):
        path = OUT / f"records-{local:04d}.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["project", "budget", "actual"])
            writer.writerow(
                [f"Project-{local % 50:02d}", 100000 + local * 125, 95000 + local * 125]
            )
        add(path.name, "csv", [{"row": 2, "columns": "A:C"}])
    for local in range(50):
        extension = "md" if local % 2 else "txt"
        path = OUT / f"notes-{local:04d}.{extension}"
        path.write_text(
            f"Project Project-{local % 50:02d} approval note. Budget {100000 + local * 125}.\n",
            encoding="utf-8",
        )
        add(path.name, extension, [{"line": 1}])
    (OUT / "manifest.json").write_text(
        json.dumps(
            {
                "dataset": "synthetic-provenyxis-multiformat-v2",
                "schema_version": "2.0",
                "documents": records,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "documents": len(records),
                "formats": {
                    fmt: sum(record["format"] == fmt for record in records)
                    for fmt in sorted({record["format"] for record in records})
                },
            }
        )
    )


if __name__ == "__main__":
    main()
