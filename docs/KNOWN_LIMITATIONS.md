# Known limitations

- The current benchmark is a one-case synthetic smoke test, not an enterprise accuracy evaluation.
- Native PDF, Excel and PowerPoint extraction is covered; Tesseract OCR is not verified until its executable is installed.
- Sentence Transformer and Qdrant adapters are implemented as optional boundaries but are not validated in the current environment.
- Processing is synchronous; SQLite job records provide visibility but not a durable worker queue.
- The browser UI is a functional retrieval laboratory, not the full multi-workspace enterprise workbench.
- Local API-key protection is not a replacement for production identity, key rotation, TLS, or centralized authorization.

Implemented and verified: text/Markdown/CSV ingestion, deterministic IDs, versions, SQLite provenance, BM25, deterministic dense retrieval, RRF, access-policy filtering, metrics primitives, FastAPI contract and static UI.

Partially implemented: native PDF/Excel/PowerPoint adapters are optional extras; image OCR is an explicit unavailable adapter until OCR configuration is installed.

Proposed only: Qdrant, cross-encoder reranking, durable queue workers, live LLM generation, full table reconstruction, production authentication and external deployment.

The fixture corpus is synthetic and does not represent employer documents.
