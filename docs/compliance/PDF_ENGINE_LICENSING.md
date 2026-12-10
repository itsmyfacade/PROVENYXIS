# PDF engine licensing decision record

The production native PDF extractor uses `pypdf`, `pdfplumber` and
`pypdfium2`, with Tesseract used for raster OCR fallback. PyMuPDF is retained
only in the development extra for fixture generation and historical comparison.
Its upstream PyPI listing identifies an AGPL build and a commercial licensing
path, which remains relevant if development artifacts are distributed.

Status: **REQUIRES FOUNDER DECISION / LEGAL REVIEW before affected release**.

The combined adapter was evaluated behind the existing extraction contract,
including page order, source locations, rendering, mixed native/OCR PDFs and
tables. The production dependency migration is now explicit in `pyproject.toml`;
historical comparison tooling remains development-only.

## Phase 08 spike result

`scripts/pdf_compatibility_spike.py` executed on a two-page mixed fixture:

- `pypdf` 7.3.0: native text and page boundaries passed; no bounding boxes or table extraction in the tested path.
- `pdfplumber` 0.11.11: native text, page boundaries and word boxes passed; table API is available; rendering is not its role.
- `pypdfium2` 5.15.2: page rendering passed; text extraction is not provided by the tested API.

The combined adapter is now the production path. Remaining release work is
artifact-level license and native-dependency review; AGPL-3.0-only now governs
PROVENYXIS-authored material and does not change the terms of any PDF engine.
