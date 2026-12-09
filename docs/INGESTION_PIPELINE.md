# Ingestion pipeline

Bytes -> extension validation -> content hash -> stable document/version IDs -> format adapter -> structural text -> deterministic chunks -> SQLite provenance rows -> ready/failed job. Re-ingesting identical bytes produces the same version identity; a changed hash creates a new version and deactivates old chunks.
