# API contracts

- `GET /health` and `GET /readiness` provide local checks.
- `POST /v1/documents` accepts raw bytes with `X-Filename`, `X-Department`, `X-Project`, `X-Document-Type`, and `X-Access-Policy` headers.
- Project and department headers are optional for ordinary imports. Missing values resolve to the active workspace's `Workspace sources` collection and `General` department without changing document identity.
- `GET /v1/projects` returns authorized project and department choices. `POST /v1/projects` creates a project, and `PATCH /v1/projects/{project_name}` renames one while preserving document identities.
- `PATCH /v1/documents/{document_id}/classification` reclassifies an authorized document without changing its document, version, chunk, or content identities.
- `GET /v1/retrieval-capabilities` reports configured retrieval modes. BM25, deterministic dense retrieval, and hybrid retrieval are available locally; optional semantic and reranking modes are reported unavailable unless their dependencies are configured.
- `GET /v1/workspaces` returns stable workspace identifiers with active and primary state. `POST /v1/workspaces` creates a managed workspace, `PATCH /v1/workspaces/{id}` renames it, `POST /v1/workspaces/{id}/activate` switches the active database, `POST /v1/workspaces/{id}/primary` changes the startup default, and `DELETE /v1/workspaces/{id}` requires the exact display name as confirmation.
- `POST /v1/retrieve` accepts `{query, mode, top_k, department, project, access_policy}` and returns provenance-rich ranked evidence.
- `POST /v1/project/save` and `POST /v1/project/export` create validated `.pvp` snapshots containing the workspace database and persisted source bytes. `POST /v1/project/open` validates an uploaded snapshot before replacing the active workspace database, and `GET /v1/project/recoveries` plus `POST /v1/project/recover/{filename}` expose local recovery checkpoints. Snapshot archives reject traversal, unsupported schemas, duplicate paths, and digest mismatches.
- The standard PROVENYXIS API intentionally exposes no Route Home diagnostic endpoint. Route Home validation remains separate research and is excluded from the desktop source snapshot and package.

The upload endpoint is intentionally raw-byte based so the core does not require `python-multipart`.
