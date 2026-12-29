# API contracts

- `GET /health` and `GET /readiness` provide local checks.
- `POST /v1/documents` accepts raw bytes with `X-Filename`, `X-Department`, `X-Project`, `X-Document-Type`, and `X-Access-Policy` headers.
- `POST /v1/retrieve` accepts `{query, mode, top_k, department, project, access_policy}` and returns provenance-rich ranked evidence.

The upload endpoint is intentionally raw-byte based so the core does not require `python-multipart`.
