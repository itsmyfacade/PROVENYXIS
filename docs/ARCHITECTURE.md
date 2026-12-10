# PROVENYXIS Architecture

PROVENYXIS is the canonical current product identity. The `provenyxis` Python
package, API paths and environment variables are the active namespace. The
stable `POST /v1/retrieve` endpoint remains the supported AEGIS retrieval
contract. Historical workspaces and persisted evidence are supported through
explicit, non-destructive migration and recovery behavior; historical records
and immutable release history are not rewritten.

Browser -> FastAPI -> ingestion/retrieval services -> SQLite provenance store.

Retrieval: query -> authorization filter -> BM25 and deterministic dense retrieval -> RRF -> ranked EvidenceChunk records with SourceReference.

PROVENYXIS stops at evidence retrieval. AEGIS remains responsible for investigation workflow, synthesis and evidence verification.
