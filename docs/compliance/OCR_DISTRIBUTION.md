# OCR distribution review

PROVENYXIS uses the `pytesseract` Python binding and discovers the installed
Tesseract executable through `PROVENYXIS_TESSERACT_CMD` or the standard Windows path.

Verified executable:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
Tesseract 5.5.3.20260724
```

The binding and installed native distribution are separate artifacts. Before
shipping an installer or Docker image, record the distributor, binary hash,
Leptonica and codec libraries, tessdata provenance, language-data licenses,
notices and modification obligations. The installation is usable for local
development and validation; it is not approved as a bundled redistribution payload.
