"""Verify representative ingestion survives close/reopen in project runtime storage."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore

ROOT = Path(__file__).parents[1]


def main() -> None:
    runtime = ROOT / "data" / "runtime"
    runtime.mkdir(parents=True, exist_ok=True)
    db_path = runtime / "phase10-persistence.sqlite3"
    artifact_path = runtime / "phase10-persistence-acceptance.json"
    corpus = ROOT / "data" / "synthetic" / "multiformat-v2"
    samples = ["native-0000.pdf", "scanned-0000.pdf", "workbook-0000.xlsx"]
    store = ProvenyxisStore(db_path)
    records = []
    for filename in samples:
        payload = (corpus / filename).read_bytes()
        result = ingest_bytes(store, filename, payload, document_id=f"persistence-{filename}")
        active = store.active_chunks()
        records.append(
            {
                "filename": filename,
                "document_id": result["document_id"],
                "version_id": result["version_id"],
                "content_hash": hashlib.sha256(payload).hexdigest(),
                "job_id": result["job_id"],
                "chunk_count": result["chunks"],
                "active_chunk_ids": [chunk.chunk_id for chunk in active if chunk.document_id == result["document_id"]],
                "extraction_method": result["extraction_method"],
            }
        )
    before = store.list_documents()
    del store
    reopened = ProvenyxisStore(db_path)
    after = reopened.list_documents()
    resolved = [reopened.get_chunk(chunk_id) is not None for record in records for chunk_id in record["active_chunk_ids"]]
    artifact = {
        "database": str(db_path),
        "database_sha256": hashlib.sha256(db_path.read_bytes()).hexdigest(),
        "documents_before_restart": len(before),
        "documents_after_restart": len(after),
        "evidence_resolved_after_restart": all(resolved),
        "records": records,
    }
    artifact_path.write_text(json.dumps(artifact, indent=2, sort_keys=True), encoding="utf-8")
    print(json.dumps(artifact, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
