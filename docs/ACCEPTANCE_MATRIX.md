# Acceptance matrix

| Requirement | Status | Evidence |
|---|---|---|
| Text, Markdown, CSV ingestion | Implemented and verified | `tests/test_core.py`, HTTP upload |
| PDF, Excel, PowerPoint extraction | Implemented and verified | Combined `pypdf` + `pdfplumber` + `pypdfium2` PDF adapter; `tests/test_formats.py` |
| Production PDF dependency migration | Implemented, locally validated | `pyproject.toml` production documents extra no longer declares PyMuPDF; PyMuPDF retained only in dev for fixture generation |
| Image and scanned-PDF OCR | Implemented and verified locally | `src/provenyxis/extract.py`, `tests/test_ocr_actual.py`; PNG, JPEG, rotated, noisy, scanned and mixed PDFs passed |
| Stable IDs, hashes, versions | Implemented and verified | ingestion tests and repeated fixture run |
| Active-version consistency | Implemented and verified for staged local ingestion | `ProvenyxisStore.stage_document`, `add_chunks(active=0)`, `activate_version`; failed reprocessing regression test |
| BM25, deterministic dense, RRF | Implemented and verified | retrieval tests and benchmark runner |
| Sentence Transformer embeddings | Implemented and verified for local execution | `src/provenyxis/semantic.py`; MiniLM loaded, 384 dimensions, normalized vectors |
| Qdrant local adapter | Implemented and verified for local persistence | `src/provenyxis/qdrant_store.py`; UUID vector insert/search/reopen check |
| Cross-encoder reranking | Implemented and verified locally | `src/provenyxis/rerank.py`, API `mode=rerank`, cached model route test |
| Live FastAPI runtime | Implemented and verified | Uvicorn on port 8100; HTTP smoke test |
| Evidence and job endpoints | Implemented and verified | HTTP smoke test |
| Local API-key boundary | Implemented and verified for configured identity mapping | `src/provenyxis/auth.py`; `PROVENYXIS_IDENTITIES` maps server-held credentials to roles; client role headers are ignored |
| Durable worker queue | Implemented and verified for local document processing | `POST /v1/documents/async` -> `scripts/worker.py` -> ready/searchable evidence; lease recovery and staged activation tests pass; process restart remains unverified |
| Enterprise workbench | Partially implemented | API-backed Overview, Library, Retrieval, Finance, Legal and System Health views in `frontend/index.html`; remaining extraction/version/benchmark views and browser E2E remain |
| Docker, CI, production deployment | Proposed only | intentionally not introduced in this local phase |
| AEGIS executable integration | Implemented and host-verified in disposable copy | Historical host run loaded `_disposable-aegis`, reached live PROVENYXIS HTTP retrieval, proved a unique source answer and exact canonical citation, and verified insufficient-evidence abstention; original AEGIS remained isolated |
| 150-case development benchmark | Implemented and verified | `data/runtime/development-benchmark.json` |
| 1,500-document enterprise corpus | Implemented and verified as generated artifacts | `scripts/generate_enterprise_dataset.py`; resumable ingestion runner is available but full ingestion is not yet executed |
| 2,500 enterprise evaluation cases | Implemented and verified | enterprise manifest and duplicate audit |
| Enterprise BM25 benchmark | Implemented and verified | `enterprise-benchmark-bm25.json` |
| Enterprise deterministic dense benchmark | Implemented and verified | `enterprise-benchmark-dense.json` |
| Enterprise hybrid benchmark | Implemented and verified | `enterprise-benchmark-hybrid.json` |
| Live PROVENYXIS client | Implemented and verified | `scripts/run_aegis_integration.py` |
| AEGIS EvidenceRecord mapping | Implemented and verified | actual read-only AEGIS schema |
| Full AEGIS LangGraph execution | Implemented and host-verified in disposable copy | Five-node graph executed through connected acceptance; no original AEGIS modification authorized |
| Baseline metric audit | Implemented and verified | all baseline cases have one relevant document |
| Corrected benchmark manifest | Implemented and verified | `enterprise-corrected-v2` preserves baseline and adds multi-evidence semantics |
| Actual multiformat corpus | Implemented and verified | 1,500 files with required format counts |
| OCR execution | Implemented and verified locally | Tesseract 5.5.3 at `C:\Program Files\Tesseract-OCR\tesseract.exe`; native, image, rotated, noisy, scanned and mixed PDF tests pass |
| Pretrained semantic model execution | Implemented and verified locally | `scripts/diagnose_models.py`; MiniLM load and embedding similarity passed |
| Cross-encoder reranking | Implemented and verified locally | relevant passage scored above unrelated passage; live route returned reranked evidence |
| Enterprise benchmark execution | Partially implemented | Corrected deterministic strategies verified; 150-case pretrained development run verified; full six-strategy enterprise run remains unexecuted |
| Permanent corpus ingestion | Implemented and verified | 1,500/1,500 ready, 0 failed; database has 1,500 documents and 1,500 active chunks; manifest IDs match |
| Browser acceptance | Implemented and verified for current workbench slice | Direct Playwright Chromium desktop/mobile run passed with 0 console errors |

## Corrected benchmark execution

`scripts/run_corrected_benchmark.py` executed against the corrected manifest:

| Strategy | Cases | Recall@5 | Precision@5 | Hit@5 | MRR | nDCG |
|---|---:|---:|---:|---:|---:|---:|
| BM25 | 2,000 | 0.7185 | 0.1950 | 0.9730 | 0.4588 | 0.4670 |
| Deterministic dense | 2,000 | 0.1300 | 0.0359 | 0.1790 | 0.0974 | 0.0923 |
| Hybrid RRF | 2,000 | 0.5215 | 0.1427 | 0.7105 | 0.3808 | 0.3676 |

The remaining 500 cases were excluded from ordinary retrieval metrics: 200 OCR-dependent,
150 insufficient-evidence, and 150 authorization cases.

## Phase 06A environment findings

- Target Git metadata is non-bare with valid `HEAD` and `core.bare=false`, but has no index and `git status` fails with `this operation must be run in a work tree`; no metadata repair was attempted.
- Python 3.12.10 is the canonical isolated runtime used for validation.
- Tesseract is absent from PATH and standard Windows locations; OCR remains blocked.
- Sentence Transformer package discovery succeeds, but staged model initialization has not yet completed reliably; pretrained embeddings remain blocked.
- Qdrant local persistence works with real vectors across client restart.
- Docker configuration can be inspected, but Docker engine runtime remains unverified.
