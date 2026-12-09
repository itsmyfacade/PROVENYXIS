# ATLAS execution ledger

## Phase 06A — environment and repository recovery

| Task | Status | Validation | Artifact / next action |
|---|---|---|---|
| Preserve baseline artifacts | VERIFIED | Existing manifests and SHA-256 records retained | `data/synthetic/enterprise/`, `data/runtime/` |
| Diagnose Git work-tree failure | DIAGNOSED, NOT FIXED | `git rev-parse` succeeds; `git status` fails; no index exists | Owner review before metadata repair |
| Establish Python runtime | VERIFIED | Python 3.12.10 isolated environment used | Use absolute `.venv\Scripts\python.exe` |
| OCR execution | VERIFIED | Tesseract discovery and five actual OCR tests passed | Extend CER/WER and structured-field research |
| Pretrained embeddings | VERIFIED | MiniLM loaded; 384-dimensional normalized embeddings executed | Add semantic mode to corrected benchmark |
| Cross-encoder reranking | VERIFIED | Cached MS MARCO cross-encoder loaded and live `mode=rerank` route returned scored evidence | Add reranking comparison to corrected benchmark |
| Pretrained development research | VERIFIED | 150 development cases executed for MiniLM dense, hybrid and rerank; rerank p50 latency ~130 ms | Run full corrected enterprise comparison |
| Qdrant persistence | VERIFIED | Insert, query, close, reopen, query succeeded | Extend with metadata/version lifecycle |
| Durable job state | VERIFIED FOR LOCAL INGESTION | Async upload, worker process and searchable evidence passed | Add restart/interruption and staged activation tests |
| Corrected benchmark | VERIFIED | 2,000 eligible cases completed; 500 excluded by category | Add pretrained semantic and reranking comparisons |
| AEGIS integration | PARTIAL | Live HTTP client and EvidenceRecord mapping passed | Execute actual workflow in approved disposable copy |
| Docker runtime | BLOCKED | Engine pipe permission denied | Start Docker Desktop/engine and rerun runtime checks |

## Phase 08 evidence

| Requirement | Status | Evidence |
|---|---|---|
| PDF licensing decision | PARTIAL | Production documents extra now uses `pypdf`, `pdfplumber`, `pypdfium2`; PyMuPDF remains development-only and artifact-level notices still require review |
| Durable upload-to-worker path | VERIFIED | `POST /v1/documents/async`, `scripts/worker.py`, live queued -> ready -> retrieval test |
| OCR engine integration | VERIFIED | Tesseract discovery/configuration and 5 actual OCR tests |
| Pretrained semantic retrieval | VERIFIED | MiniLM cached model, 384-dimensional embeddings, live semantic route |
| Cross-encoder reranking | VERIFIED | Cached MS MARCO model and live `mode=rerank` route |
| Full multiformat corpus indexing | NOT STARTED | Representative extraction verified; full 1,500-file worker ingest remains |
| Six-strategy corrected benchmark | PARTIAL | 3 deterministic strategies executed; pretrained strategy artifacts remain |
| Full AEGIS workflow | NOT VERIFIED | Evidence-contract mapping exists; protected original repository unchanged |
| Enterprise workbench/browser E2E | NOT STARTED | Current frontend remains a minimal API-facing prototype |
| Desktop and installers | NOT STARTED | No platform artifact built |
| Docker runtime | BLOCKED | Docker engine pipe permission denied |

## Phase 06B–06F continuation

- Phase 06B: pretrained retrieval and cross-encoder evaluation.
- Phase 06C: durable processing, source-authorized Finance/Legal operations and API hardening.
- Phase 06D: actual AEGIS workflow execution in a disposable copy only.
- Phase 06E: functional enterprise workbench and browser acceptance.
- Phase 06F: independent release acceptance after mandatory gates are verified.

No task is marked complete merely because documentation or a placeholder interface exists.

## Phase 09 — functional closure pass

| Task | Status | Validation | Artifact / next action |
|---|---|---|---|
| Combined PDF extraction path | VERIFIED LOCALLY | `tests/test_formats.py` and `tests/test_ocr_actual.py`: 9 passed; native text, scanned-page OCR and mixed PDF paths exercised | `src/atlas/pdf_adapter.py`; retain PyMuPDF only for fixture generation/spike until dependency/licensing decision |
| Staged version activation | VERIFIED LOCALLY | Full regression 20 passed; failed reprocessing preserves prior active chunks | `src/atlas/store.py`, `src/atlas/ingest.py`, `tests/test_async_worker.py` |
| Resumable multiformat ingestion runner | IMPLEMENTED, NOT RUN AT FULL SCALE | Script supports manifest, SQLite DB, JSONL resume records and bounded `--limit`; only code validation performed | `scripts/ingest_multiformat_corpus.py`; run full corpus in a controlled validation window |
| Full six-strategy enterprise evaluation | NOT VERIFIED | Existing 150-case pretrained development run is verified; full corrected enterprise comparison not executed | Extend `scripts/run_pretrained_benchmark.py` with checkpoints and run against held-out data |
| Actual AEGIS workflow | NOT VERIFIED | HTTP client and EvidenceRecord mapping remain verified; original AEGIS untouched | Execute only in a disposable AEGIS copy |
| Enterprise workbench/browser acceptance | NOT STARTED | No full 11-view workbench or browser E2E run | Implement independently of protected repositories |
| Compliance/release decision | BLOCKED BY OWNER/LEGAL INPUT | Distribution policy, native OCR artifacts, model lineage and SBOM notices are not finalized | Complete artifact-level inventory before release |

## Phase 10 — persistent execution checkpoint

| Task | Status | Validation | Artifact / next action |
|---|---|---|---|
| Permanent runtime persistence | VERIFIED | `scripts/persistence_acceptance.py`; 3 representative files survived close/reopen and evidence resolved | `data/runtime/phase10-persistence.sqlite3`, `phase10-persistence-acceptance.json` |
| Durable corpus ingestion | RUNNING, NOT ACCEPTED | Persistent process PID 51272; 270 ready, 0 failed at checkpoint; PDF-only segment observed | `data/runtime/multiformat-v2-ingest.jsonl`; reconcile final counts after process completion |
| Production PDF dependency migration | IMPLEMENTED, LOCALLY VALIDATED | `pyproject.toml` documents extra uses pypdf/pdfplumber/pypdfium2; PyMuPDF moved to dev extra; 21 tests pass | Complete clean environment install and artifact-level license review |
| Server-derived authorization | IMPLEMENTED AND VERIFIED LOCALLY | `ATLAS_IDENTITIES` mapping test passes; client role ignored | Extend to every source/download/version boundary |
| Enterprise workbench | PARTIALLY IMPLEMENTED | API-backed six-view workbench; frontend script parses; HTTP UI smoke passed | Add document detail, extraction inspector, version, processing and benchmark views |
| Direct browser E2E | VERIFIED FOR CURRENT WORKBENCH SLICE | Playwright Chromium executed desktop/mobile startup, navigation, retrieval, Finance and Legal; 0 console errors; screenshots persisted | `scripts/browser_acceptance.py`, `data/runtime/browser-acceptance/`; expand coverage as missing workspaces are implemented |
| AEGIS five-stage workflow | HOST-VERIFIED IN DISPOSABLE COPY | Host acceptance reached all five nodes, proved the unique ATLAS-only causal fact and exact citation, and returned insufficient_evidence for the counterfactual; original repository unchanged | `_disposable-aegis/src/agents.py`; `C:\Users\Badte\AppData\Local\Temp\atlas-host-acceptance-4bjn1i56` |
