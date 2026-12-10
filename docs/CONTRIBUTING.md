# Contributing

PROVENYXIS is an independent educational project. Keep changes reproducible and local.

1. Create an isolated Python environment.
2. Install `.[dev,documents]`.
3. Run `ruff check src tests scripts`.
4. Run `pytest -q`.
5. Run `python -m compileall -q src`.
6. Do not commit runtime databases, source documents, credentials, or evaluator-only ground truth.

When adding an extractor, provide an independent fixture and distinguish native extraction, OCR, and inferred structure in the result metadata.
