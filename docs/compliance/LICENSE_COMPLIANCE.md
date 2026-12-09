# ATLAS license compliance review

This is a technical inventory, not legal advice or license clearance. The
project does not currently declare a project license in this repository.

## Initial disposition

- Standard permissive Python dependencies are suitable for further review for local development and a source-available educational demo, subject to notices.
- PyMuPDF 2.2 requires a Founder decision before distributing proprietary or commercial ATLAS artifacts. Its PyPI listing identifies AGPL and commercial licensing paths.
- Tesseract upstream licensing and the installed Windows distributor package must be audited separately before bundling binaries or language data.
- The two Hugging Face models identify Apache-2.0 model licenses, but exact revisions, base-model lineage, dataset terms and redistribution mode require review before shipping model packs.
- No model cache, generated corpus, installer, or native OCR installation is approved for public redistribution by this document.

Evidence: https://pypi.org/project/PyMuPDF/, https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2, https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2, and https://github.com/tesseract-ocr/tesseract.

Verification date: 2026-12-07.
