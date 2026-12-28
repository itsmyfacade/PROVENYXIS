# Known limitations

- The current benchmark is a one-case synthetic smoke test, not an enterprise accuracy evaluation.
- Native PDF, Excel and PowerPoint extraction is covered. Tesseract OCR is installed and verified against the supplied image and scanned-PDF fixtures; interactive extraction correction remains unsupported.
- TIFF images decoded by Pillow as signed 32-bit mode `I` are rejected before OCR preprocessing while CVE-2026-137940 has no upstream patched release. Normal PNG, JPEG, supported TIFF, PDF OCR and Office image paths remain enabled.
- Sentence Transformer and Qdrant adapters are implemented as optional boundaries but are not validated in the current environment.
- Processing is synchronous; SQLite job records provide visibility but not a durable worker queue.
- The browser UI now exposes persistent project and department classification, source-grounded Finance and Legal workflows, version history, and a read-only benchmark artifact viewer. Benchmark execution remains unavailable unless evaluation infrastructure is separately configured.
- Semantic and cross-encoder reranking require the verified local model cache. They remain unavailable on clean machines until the user installs the approved local models. No remote inference or silent fallback is used.
- Legal comparison requires two authorized indexed versions of the same document. It does not provide legal conclusions, restoration, or deletion operations.
- Local API-key protection is not a replacement for production identity, key rotation, TLS, or centralized authorization.
- Workspace lifecycle controls are implemented for the local desktop registry. Native GUI acceptance of switching and destructive confirmation remains required on a real packaged desktop build.
- The native launcher does not yet provide a separately measured earliest-boot splash screen. Current diagnostics record startup entry and failures, and the window opens only after backend readiness.
- Route Home diagnostic research is intentionally excluded from the standard PROVENYXIS API, frontend and packaged source snapshot. Its separate research files remain preserved outside the desktop integration boundary.
- Diagnostic.7 packaged backend startup and browser acceptance are verified. Native GUI interaction remains host-dependent and was not claimed from browser evidence.

Implemented and verified: text/Markdown/CSV ingestion, deterministic IDs, versions, SQLite provenance, BM25, deterministic dense retrieval, RRF, access-policy filtering, metrics primitives, FastAPI contract and static UI.

Partially implemented: native PDF/Excel/PowerPoint adapters are optional extras; interactive OCR correction remains unsupported.

Proposed only: Qdrant, durable queue workers, live LLM generation, full table reconstruction, production authentication and external deployment.

The supplied public-record corpus is a controlled public-record acceptance collection, not employer data. Formula recalculation and scanned-image OCR correction remain separate acceptance items. Model downloads require explicit user consent and verified pinned sources.
