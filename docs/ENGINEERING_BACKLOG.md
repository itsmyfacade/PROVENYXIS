# ATLAS engineering backlog

## Phase 06A control

Phase 06A is active. Environment recovery is being separated from unfinished
software so an unavailable dependency does not disguise an implementation gap.

| Workstream | Status | Next executable action |
|---|---|---|
| Git work-tree recovery | Environment blocker | Owner review of incomplete `.git` metadata; do not reinitialize without approval |
| OCR runtime | Environment dependency unavailable | Install trusted Tesseract or provide an executable path, then run OCR fixtures |
| Pretrained embeddings | Verified locally and in preserved 2,000-case artifact | Run or reconcile corrected-manifest evaluation without replacing the historical artifact |
| Cross-encoder | Verified locally and in preserved 2,000-case artifact | Add corrected-manifest evaluation and comparable timing boundaries |
| Corrected benchmark | Manifest audited; full compatible execution pending | Run non-OCR strategies against corrected manifest and record denominators |
| Durable worker | Partially implemented | Wire extraction/indexing handler into a long-running service and test restart |
| AEGIS workflow | Host-verified in disposable copy | Preserve the causal acceptance artifact and keep original AEGIS untouched |
| Enterprise workbench | Partially implemented | Build functional views against live API data |

## Completed in Phase 04

- Executed the 150-case development benchmark across BM25, deterministic dense, and hybrid retrieval.
- Added configurable smoke, development, enterprise, and stress dataset profiles.
- Generated and quality-checked the 1,500-document / 2,500-case enterprise profile.
- Executed all 2,500 enterprise cases for BM25, dense, and hybrid retrieval using a reusable retrieval index.
- Validated the live ATLAS HTTP client against the running service.
- Mapped live ATLAS evidence into the actual AEGIS `EvidenceRecord` contract.

## Remaining implementation work

- Install and validate Tesseract OCR for image and scanned-PDF cases.
- Resolve Sentence Transformer model initialization and run real MiniLM embeddings.
- Validate persistent Qdrant collections and metadata filtering.
- Implement and validate cross-encoder reranking.
- Add OCR, semantic, Qdrant, and reranking strategies to the enterprise benchmark.
- Complete durable worker execution, retry backoff, and restart recovery.
- Complete the multi-view enterprise workbench and browser E2E tests.
- Run full AEGIS workflow integration in a disposable AEGIS copy.
- Complete Docker image and Compose runtime validation.

## Next executable checkpoint

Run the remaining compatible corrected-manifest strategies with stable case-level checkpoints, then execute the specialized OCR, authorization, and insufficiency evaluations. Do not overwrite `enterprise-pretrained-2000.json`.

## Phase 05 evidence

- The original `synthetic-atlas-enterprise-v2` manifest is preserved unchanged.
- The corrected `enterprise-corrected-v2` manifest separates zero-evidence, multi-evidence, authorization, and OCR-dependent cases.
- The multiformat corpus is generated under `data/synthetic/multiformat-v2/` and is ignored by Git.
- Baseline metric behavior is documented: one relevant document per case caused Recall@5 = Hit@5 and Precision@5 = Recall@5 / 5.

## Enterprise pretrained artifact audit

- `data/runtime/enterprise-pretrained-2000.json` was produced on the normal host and is preserved with SHA-256 `d3f6bf28e315cdf02689ce31fd5157c529aace6aefb0974463eff8e71813c503`.
- The 41-document discrepancy is explained by the benchmark's public authorization filter: 1,459 public and 41 restricted documents, with all 1,500 present and active in the benchmark database.
- The legacy artifact has 2,000 cases with one target each. The corrected V2 manifest has 150 zero-target, 1,300 one-target, and 1,050 two-target cases.
- `scripts/audit_enterprise_benchmark.py` writes the reconciliation to `data/runtime/enterprise-pretrained-2000-audit.json`.
- Historical p50 timings are not comparable end-to-end measurements because the runner starts strategy timers after query embedding and, for reranking, after candidate generation.
- `src/atlas/evaluate.py` now de-duplicates candidate identities before metric calculation; a regression test covers repeated candidates.
- `scripts/run_corrected_benchmark.py` now reports stages, writes atomic checkpoints, persists per-case rows during execution, records failures, supports `--max-cases`, and supports `--database` to reuse a compatible existing index.
- Corrected V2 case IDs match `data/runtime/enterprise-pretrained.sqlite3`; they do not match `data/runtime/multiformat-v2.sqlite3`, so the latter must not be used for corrected-manifest scoring without an explicit identity reconciliation.

## Corrected deterministic artifact reconciliation

- `data/runtime/corrected-deterministic-2000.json` was independently inspected after the Founder-run benchmark; SHA-256 is `bfdbf3f0f060d3729e639343498d930d8be388e292bbfa9938fad06022e942ad`.
- The artifact contains 2,000 manifest-prefix cases: 1,500 development and 500 validation; all 500 held-out cases are excluded by `cases[:max_cases]`.
- It contains 1,800 completed answerable non-OCR cases for each of BM25, deterministic dense, and deterministic hybrid, for 5,400 completed strategy evaluations, plus 200 OCR-labelled cases reported as blocked.
- The selected prefix contains no authorization, insufficiency, or zero-target cases. Those specialized evaluations remain outstanding.
- Exact case/category/partition coverage is recorded in `docs/CORRECTED_BENCHMARK_COVERAGE.md`.

## Current acceptance boundary

The corrected deterministic artifact is verified evidence of a completed
development-plus-validation run, not full six-strategy enterprise acceptance.
Corrected pretrained execution, OCR, authorization, insufficiency evaluation,
source-grounded Finance and Legal workflows, complete evidence-journey
acceptance, and clean-checkout/product distribution validation remain separate
requirements unless their own artifacts are produced.

## Phase 06A implementation evidence

- `src/atlas/store.py` now supports durable job attempts, availability times, leases, stages, atomic claims, completion and bounded retry state.
- `src/atlas/worker.py` now supports durable `run_once` execution and expired-lease recovery.
- `tests/test_worker.py` covers completion, retry exhaustion and lease recovery.
- `scripts/doctor.py` provides bounded, non-mutating environment diagnostics.
- `scripts/setup.ps1`, `scripts/start.ps1`, and `scripts/start_worker.ps1` document the canonical Windows workflow; the worker launcher exits explicitly until an application-specific handler is wired.
- `scripts/diagnose_models.py` verified NumPy, PyTorch CPU, Transformers, Sentence Transformers, MiniLM configuration, weights and embedding inference.
- `scripts/run_corrected_benchmark.py` completed 2,000 non-OCR/non-authorization/non-insufficient-evidence cases and records the 500 excluded cases explicitly.

## Phase 08 implementation evidence

- PDF licensing remains a release decision: PyMuPDF 2.2 is retained while the alternative-engine spike is pending; no license was changed.
- `src/atlas/ingest.py` now supports durable payload enqueueing and worker processing.
- `src/atlas/api.py` exposes `POST /v1/documents/async` without changing synchronous upload behavior.
- `scripts/worker.py` and `scripts/start_worker.ps1` execute the queued extraction path.
- Live API-to-worker acceptance passed: queued upload -> ready job -> searchable evidence, with one recorded processing attempt.
- MiniLM and cross-encoder retrieval are locally verified against the configured `.model-cache`.
- Remaining Phase 08 work: complete multiformat corpus indexing, OCR quality metrics, full corrected six-strategy benchmark, authorization/insufficiency evaluations, desktop packaging, Docker runtime and release compliance; the current eleven-view browser suite now passes on the normal host.

## Connected integration correction

- Root cause: `scripts/run_investigation.py` originally launched the child with the protected AEGIS checkout as its working directory. Python therefore resolved that checkout's `src` package at `sys.path[0]`, shadowing `_disposable-aegis` despite `PYTHONPATH`.
- Correction: the connected child now runs from `_disposable-aegis`; `AEGIS_DATABASE_PATH` is explicitly preserved as the protected AEGIS database for read-only operational evidence.
- Host evidence: `C:\Users\Badte\AppData\Local\Temp\atlas-host-acceptance-4bjn1i56` passed runtime identity, unique ATLAS-only source, exact ATLAS citation, five-node trace, completed status, and insufficient-evidence negative path.
- Remaining independent work: full six-strategy enterprise research, eleven-view browser reacceptance, source-grounded Finance/Legal, Docker runtime, packaging, remote CI and release publication remain separate acceptance items.
