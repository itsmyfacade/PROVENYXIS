# PROVENYXIS Architecture

PROVENYXIS is the current product name. The internal `atlas` Python package,
API paths and environment variables remain compatibility identifiers until a
versioned migration proves persisted-workspace and AEGIS compatibility.

Browser -> FastAPI -> ingestion/retrieval services -> SQLite provenance store.

Retrieval: query -> authorization filter -> BM25 and deterministic dense retrieval -> RRF -> ranked EvidenceChunk records with SourceReference.

ATLAS stops at evidence retrieval. AEGIS remains responsible for investigation workflow, synthesis and evidence verification.
