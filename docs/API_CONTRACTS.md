# API contracts

- `GET /health` and `GET /readiness` provide local checks.
- `POST /v1/documents` accepts raw bytes with `X-Filename`, `X-Department`, `X-Project`, `X-Document-Type`, and `X-Access-Policy` headers.
- Upload callers must provide explicit project and department values. The server rejects missing classification instead of silently assigning a demo project or finance department.
- `GET /v1/projects` returns authorized project and department choices. `POST /v1/projects` creates a project, and `PATCH /v1/projects/{project_name}` renames one while preserving document identities.
- `PATCH /v1/documents/{document_id}/classification` reclassifies an authorized document without changing its document, version, chunk, or content identities.
- `GET /v1/retrieval-capabilities` reports configured retrieval modes. BM25, deterministic dense retrieval, and hybrid retrieval are available locally; optional semantic and reranking modes are reported unavailable unless their dependencies are configured.
- `POST /v1/retrieve` accepts `{query, mode, top_k, department, project, access_policy}` and returns provenance-rich ranked evidence.

The upload endpoint is intentionally raw-byte based so the core does not require `python-multipart`.
