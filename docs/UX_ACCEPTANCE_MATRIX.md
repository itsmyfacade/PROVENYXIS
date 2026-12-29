# PROVENYXIS UX acceptance matrix

This matrix records the consolidated product navigation and the evidence available for the Founder UX remediation pass.

| View | Identifier | Primary actions | Backend dependencies | Current status |
|---|---|---|---|---|
| Overview | `overview` | Navigate to Documents and Search, inspect readiness | `/health`, `/v1/overview`, `/v1/documents` | VERIFIED in disposable browser acceptance |
| Documents | `library` | Import, filter, sort, open evidence, extraction, versions and processing panels | `/v1/documents`, `/v1/jobs`, document detail endpoints | VERIFIED in disposable browser acceptance |
| Search | `retrieval` | Submit query, choose configured strategy, inspect citations | `/v1/retrieve`, `/v1/retrieval-capabilities` | VERIFIED for local BM25, dense, hybrid and rerank paths |
| Analysis | `finance` | Calculate source-linked financial facts and open document comparison | `/v1/finance/analyze`, legal comparison endpoints | VERIFIED with source-linked evidence and honest empty states |
| Settings | `system` | Theme, local model readiness, runtime, updates and advanced diagnostics | `/readiness`, `/build-info`, `/v1/models`, `/v1/benchmarks` | VERIFIED in disposable browser acceptance |
| Help & About | `about` | Read attribution, license, version and source revision with cinematic credits | `/build-info` | VERIFIED with motion, pause, replay and reduced-motion checks |

Legacy route identifiers remain internally available for contextual panels and deep-link compatibility. They are not primary navigation destinations.

## Workspace lifecycle boundary

`src/provenyxis/workspaces.py` stores stable opaque workspace identifiers separately from display names. Existing single-workspace installations are migrated into the registry without changing the database path or document identities. New workspaces receive managed directories. Rename changes registry metadata only. Deletion is permanent, confirmation-gated, refuses the final workspace, selects a replacement when needed, and is constrained to managed paths. Original external source documents are not deleted.

## Acceptance limitations

- The browser harness uses a disposable local API and does not establish native Windows GUI acceptance.
- Diagnostic.15 was independently tested as a standalone packaged process and through packaged browser acceptance. Native mouse and WebView interaction still requires Founder review.
- Native startup splash timing has not been claimed. The current launcher records startup diagnostics and opens the window after backend readiness.
- macOS native execution and production distribution remain governed by the existing release gates.
- AEGIS remains an external integration and was not modified by this remediation.
