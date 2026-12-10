# PROVENYXIS

## Enterprise Document Intelligence and Evidence Retrieval

**From information to evidence.**

PROVENYXIS is an independent educational portfolio project for turning enterprise documents into searchable, provenance-preserving evidence. It is not affiliated with NBCUniversal, Universal Creative, or any employer, and it does not use proprietary employer material.

PROVENYXIS is the current product identity. Earlier ATLAS tags and internal
`atlas.*` module, database, environment-variable and API identifiers remain as
compatibility exceptions for existing workspaces and the AEGIS integration.

## Authorship and licensing

PROVENYXIS-authored material is licensed under AGPL-3.0-only; see the complete
official [`LICENSE`](LICENSE). The repository remains private until separate
visibility authorization is granted. See
[`AUTHORS.md`](AUTHORS.md), [`COPYRIGHT`](COPYRIGHT), [`CITATION.cff`](CITATION.cff),
[`TRADEMARKS.md`](TRADEMARKS.md) and the [AGPL publication gate](docs/compliance/AGPL_PUBLICATION_GATE.md).

AGPL licensing of PROVENYXIS would not relicense third-party dependencies,
OCR runtimes, model assets, native libraries, fonts, icons or the protected
AEGIS project. Distributed binaries must be accompanied by applicable
Corresponding Source, notices and artifact provenance.

## Product overview

Complex enterprise documents are difficult to search, validate, compare, version and use safely in downstream AI systems. PROVENYXIS addresses that boundary with format-aware extraction, document/version metadata, durable processing records, source-linked chunks, authorization-aware retrieval and a typed HTTP API that downstream systems can consume.

PROVENYXIS supplies evidence. AEGIS remains responsible for investigation orchestration, operational analysis, synthesis and evidence verification. The integration boundary is `POST /v1/retrieve`; no original AEGIS source is modified in this repository.

## Verified capabilities

- 1,500 reconciled synthetic enterprise documents in the persistent multiformat baseline.
- Native PDF, Excel, PowerPoint, CSV, text and Markdown extraction paths.
- Raster image and scanned-PDF OCR paths when a local OCR runtime is available.
- Stable content hashes, document identities, versions and active-version protection.
- SQLite persistence for documents, versions, chunks and processing jobs.
- BM25 lexical retrieval and deterministic local dense retrieval.
- Optional Sentence Transformer embeddings and Qdrant persistence.
- Reciprocal Rank Fusion and optional cached cross-encoder reranking.
- Server-side identity mapping and authorization filtering before result delivery.
- Source references, page/sheet/slide metadata and evidence resolution.
- FastAPI endpoints, OpenAPI documentation and an API-backed local workbench.
- Deterministic Finance and Legal demonstration endpoints with human-review boundaries.
- Disposable-copy AEGIS integration harness and product demonstration tooling.

Capabilities are classified in `docs/ACCEPTANCE_MATRIX.md`. A configured dependency is not reported as runtime-verified until its actual command succeeds.

## Engineering objectives

1. Preserve source provenance from file to evidence result.
2. Keep document lifecycle state recoverable and version-aware.
3. Separate lexical, semantic, fused and reranked retrieval strategies.
4. Apply authorization before evidence enters a response or downstream context.
5. Make evaluation, limitations and failure behavior inspectable.

## System architecture

```mermaid
flowchart LR
  D[Documents] --> X[Format extraction and OCR]
  X --> V[Versioned metadata and provenance]
  V --> C[Evidence chunks]
  C --> I[BM25 and vector indexes]
  Q[Query] --> A[Authorization and metadata filters]
  A --> R[Retrieval API]
  I --> R
  R --> F[Source-linked evidence]
  F --> APP[Workbench and downstream applications]
```

The current release is local-first: SQLite is the system of record for document lifecycle metadata and chunks; optional vector services are retrieval accelerators rather than the provenance authority.

Model-enabled runs resolve ".model-cache/hub" through `src/atlas/model_config.py`. Set `ATLAS_MODEL_CACHE` to override it, or set `HF_HOME` to an existing platform cache. Offline acceptance uses `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`.

## Document processing lifecycle

```mermaid
flowchart LR
  U[Upload] --> V[Validate type, size and content]
  V --> J[Durable job record]
  J --> E[Extract native text or OCR]
  E --> N[Normalize and chunk]
  N --> IDX[Index candidates]
  IDX --> ACT[Activate version]
  ACT --> S[Searchable evidence]
```

Unchanged content is identified by hash. Replacement versions are staged before activation so a failed update does not discard the previous usable version.

## Extraction and OCR architecture

Format adapters live under `src/atlas/` and preserve applicable source locations. PDF processing distinguishes native extraction from OCR fallback. Excel preserves workbook/sheet identity and cell references where supported. PowerPoint preserves slide identity and extracted shape text.

OCR requires a real local OCR executable and is therefore environment-dependent. The Python binding alone is not treated as OCR acceptance. Complex table reconstruction is not claimed without supporting validation.

## Evidence chunks and provenance

Each returned chunk carries a stable chunk ID, document ID, version ID, filename/source metadata, department, project, document type, access policy and content hash. Evidence resolution uses the same authorization policy as retrieval.

## Retrieval architecture

```mermaid
flowchart LR
  Q[Query] --> P[Authorization and metadata filters]
  P --> B[BM25 lexical retrieval]
  P --> S[Semantic retrieval]
  B --> R[RRF rank fusion]
  S --> R
  R --> C[Optional cross-encoder reranking]
  C --> O[Ranked source-linked results]
```

### BM25 lexical retrieval

BM25 is useful for exact enterprise terminology, identifiers and financial labels. It is implemented as a local strategy and exposes ranked candidates, not calibrated probabilities.

### Semantic embeddings

The semantic extra supports Sentence Transformer embeddings, including MiniLM-compatible models when model assets are available. The deterministic vector provider remains an explicit lightweight/testing fallback and must not be described as pretrained semantic retrieval.

### Qdrant vector indexing

The optional Qdrant adapter supports local persistence and similarity search. Model dimension, index consistency, metadata filtering and restart behavior must be validated in the environment where the model is loaded.

### Reciprocal Rank Fusion

RRF combines independent rank positions rather than pretending BM25 and cosine scores share a calibrated scale. This preserves the distinction between lexical relevance and semantic similarity.

### Cross-encoder reranking

The reranker is implemented as an optional pretrained dependency. Its model-dependent acceptance is run only when the pinned model cache has been provisioned; model weights are not bundled in source control or in the preview desktop artifacts.

## Research methodology and current results

The repository contains historical and development benchmark artifacts. They must not be conflated:

- The reconciled corpus contains 1,500 designed synthetic documents.
- The corrected evaluation design contains 2,500 cases.
- A one-chunk-per-document baseline limitation is recorded; `tests/test_multichunk.py` independently verifies multi-chunk behavior.
- Existing benchmark files represent completed runs only where their artifact and command are present.
- The full six-strategy enterprise-scale evaluation is not claimed complete in this release.

Metrics used by the evaluation runner include Recall@K, Precision@K, Hit@K, MRR and nDCG. Denominators and answerability treatment are documented in `docs/EVALUATION_METHODOLOGY.md`.

## AEGIS interoperability

```mermaid
sequenceDiagram
  participant S as Supervisor
  participant D as Document research
  participant A as ATLAS HTTP API
  participant O as Operations analysis
  participant Y as Synthesis
  participant V as Evidence verification
  S->>D: investigation question
  D->>A: POST /v1/retrieve
  A-->>D: ranked evidence and provenance
  D->>O: evidence context
  O->>Y: operational evidence
  Y->>V: answer and citations
  V-->>S: validated report or abstention
```

The disposable integration copy executes the actual five-node graph. A citation compatibility correction accepts both AEGIS-native uppercase IDs and lowercase hexadecimal ATLAS IDs, while exact registry membership and lexical claim-support checks remain enforced. The original AEGIS working tree remains protected and unchanged by this project.

## Application workbench

The current browser workbench has six verified views:

- Overview
- Document library
- Retrieval laboratory
- Finance
- Legal
- System health

Desktop and mobile Playwright acceptance artifacts exist under `data/runtime/browser-acceptance/`. The remaining five-view enterprise workbench expansion is not represented as complete merely because the navigation can be extended.

## Developer quick start

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,documents]"
.\.venv\Scripts\python.exe -m uvicorn src.atlas.api:app --host 127.0.0.1 --port 8100
```

Open `http://127.0.0.1:8100/ui` or `http://127.0.0.1:8100/docs`.

For a disposable API database when the managed checkout is read-only:

```powershell
$env:ATLAS_DB_PATH = "$env:TEMP\atlas-demo-atlas.sqlite3"
```

## API examples

```powershell
Invoke-RestMethod http://127.0.0.1:8100/v1/retrieve -Method Post `
  -ContentType 'application/json' `
  -Body '{"query":"budget variance forecast","mode":"hybrid","top_k":5}'
```

Python integration is available through `src/atlas/client.py` and the verified example in `scripts/developer_example.py`.

## Interview demonstration

```powershell
python scripts/run_investigation.py --mode atlas --question "What evidence explains the budget variance?"
python scripts/run_investigation.py --mode aegis --question "Why would a partner receive HTTP 403 after deployment?" --scenario-id SCN-001
python scripts/run_investigation.py --mode connected --question "Why would a partner receive HTTP 403 after deployment?" --scenario-id SCN-001
```

See `docs/DEMONSTRATION_GUIDE.md` for expected output and negative-path limitations.

For one-command Windows acceptance, run `powershell -ExecutionPolicy Bypass -File scripts/host_acceptance.ps1`. It creates a disposable database snapshot, verifies both pretrained models, starts only its own API process, runs standalone and connected scenarios, executes browser acceptance, persists per-stage logs/results under a temporary directory and cleans up its child process.

## Repository organization

- `src/atlas/`: API, storage, ingestion, retrieval, auth and models.
- `frontend/`: local API-backed workbench.
- `scripts/`: fixture generation, ingestion, benchmarks, doctor and demos.
- `tests/`: regression and contract tests.
- `docs/`: architecture, operations, evaluation, security and engineering guidance.
- `data/runtime/`: local generated artifacts; excluded from source tracking.

## Security and authorization

Server-side identity mappings control access policy. Client-supplied role headers are not trusted as proof of authorization. File size, path and content checks are applied at the API boundary. Extracted text is untrusted data and is not allowed to change tool authorization.

This is not a production security certification. Enterprise deployment would still require managed identity, TLS termination, centralized policy, secret rotation, rate limiting at the edge and security review.

## Persistence and operational reliability

SQLite stores lifecycle state and evidence metadata. Jobs expose status and failure diagnostics. Staged activation preserves a previously usable version when replacement processing fails. Backup, restore and multi-worker production guarantees remain environment-specific and are documented as limitations.

## Automated testing and CI/CD

The latest accepted cross-platform preview is `v0.1.0-preview.22`, built from
source commit `16874151d05616bb0c2a53f4f6870d37d6440f83`.

- The local regression suite passed 45 tests at the release checkpoint.
- Ruff, Python compilation, JavaScript syntax, browser, theme, security and accessibility checks passed in the applicable workflows.
- Windows packaging, installer smoke and macOS ARM64 native-bundle runtime acceptance passed in desktop workflow `48406234930`.
- Native Windows/macOS graphical interaction remains unverified; no GUI pass is implied by health or browser tests.

`.github/workflows/ci.yml` and `.github/workflows/release-quality.yml` configure Python quality checks, tests, secret-pattern scanning, dependency inventory and Docker configuration validation. No remote workflow run is claimed until a repository remote exists and the workflow actually executes.

## Desktop and distribution status

The `v0.1.0-preview.22` release contains an unsigned Windows portable ZIP,
unsigned Windows Inno Setup installer, and an unsigned macOS ARM64 ZIP. It is
not a trusted-publisher or notarized release and does not bypass SmartScreen,
Gatekeeper or antivirus controls. Native graphical acceptance remains separate
in the acceptance ledger. The updater can validate and stage artifacts, but
automatic installation remains disabled until an authorized signed distribution
feed exists.

## Engineering tradeoffs

- SQLite keeps local provenance and lifecycle behavior inspectable.
- BM25 provides strong exact-term behavior for enterprise identifiers.
- Semantic retrieval is optional because model loading and redistribution have operational cost.
- RRF avoids invalid direct comparison of unlike score scales.
- Reranking can improve relevance but adds model startup and latency.
- Deterministic processing keeps the core usable without paid APIs.
- AEGIS owns investigation reasoning; ATLAS owns document evidence retrieval.

## Current limitations

See `docs/KNOWN_LIMITATIONS.md`, `docs/ACCEPTANCE_MATRIX.md` and
`docs/UPDATES_AND_RELEASES.md`. In particular, do not claim full enterprise
benchmark completion, live hosted LLM quality, production authentication,
complete OCR-quality research, native GUI acceptance, macOS packaging, signed
distribution or original-AEGIS patch application without fresh evidence.

## Documentation

- `docs/ARCHITECTURE.md`
- `docs/AEGIS_INTEGRATION.md`
- `docs/DEMONSTRATION_GUIDE.md`
- `docs/EVALUATION_METHODOLOGY.md`
- `docs/ENGINEERING_OVERVIEW.md`
- `docs/OPERATIONS_RUNBOOK.md`
- `docs/SECURITY.md`
- `docs/KNOWN_LIMITATIONS.md`
- `docs/ACCEPTANCE_MATRIX.md`
- `docs/UPDATES_AND_RELEASES.md`

## Licensing and acknowledgments

The governing license for PROVENYXIS-authored material is AGPL-3.0-only.
Public source publication and binary distribution still require artifact-level
third-party review. PyMuPDF,
Tesseract/OCR assets, model weights/tokenizers, native libraries and transitive
dependencies require artifact-level review; the runtime inventory generated by
`scripts/generate_python_sbom.py` is not legal clearance or a complete native-
binary SBOM. See `docs/compliance/UNRESOLVED_LICENSE_ISSUES.md` and
`docs/compliance/RELEASE_COMPLIANCE_CHECKLIST.md` before publishing.
