"""Resumable ingestion runner for the generated PROVENYXIS multiformat corpus."""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

from provenyxis.ingest import enqueue_bytes
from provenyxis.store import ProvenyxisStore
from provenyxis.worker import run_ingest_once

ROOT = Path(__file__).parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT / "data" / "synthetic" / "multiformat-v2")
    parser.add_argument("--manifest", type=Path, default=None)
    parser.add_argument("--db", type=Path, default=ROOT / "data" / "runtime" / "multiformat-v2.sqlite3")
    parser.add_argument("--results", type=Path, default=ROOT / "data" / "runtime" / "multiformat-v2-ingest.jsonl")
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()
    manifest_path = args.manifest or args.source / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    args.results.parent.mkdir(parents=True, exist_ok=True)
    completed = set()
    if args.results.exists():
        for line in args.results.read_text(encoding="utf-8").splitlines():
            if line.strip():
                completed.add(json.loads(line)["document_id"])
    documents = manifest["documents"][: args.limit]
    store = ProvenyxisStore(args.db)
    with args.results.open("a", encoding="utf-8") as output:
        for document in documents:
            document_id = document["document_id"]
            if document_id in completed:
                continue
            payload = (args.source / document["filename"]).read_bytes()
            started = time.perf_counter()
            queued = enqueue_bytes(
                store,
                document["filename"],
                payload,
                department=document.get("department", "finance"),
                project=document.get("project", "provenyxis-demo"),
                document_type=document.get("format", "document"),
                access_policy=document.get("access_policy", "public"),
                document_id=document_id,
            )
            result = run_ingest_once(store)
            elapsed = round(time.perf_counter() - started, 6)
            job = result["job"] if result else store.get_job(queued["job_id"])
            record = {
                "document_id": document_id,
                "filename": document["filename"],
                "format": document.get("format"),
                "source_hash": hashlib.sha256(payload).hexdigest(),
                "source_locations": document.get("source_locations", []),
                "job_id": queued["job_id"],
                "status": job["status"] if job else "unknown",
                "result": result["result"] if result else None,
                "error": job.get("error") if job else "worker returned no job",
                "processing_seconds": elapsed,
                "indexed_vectors": None,
            }
            output.write(json.dumps(record, sort_keys=True) + "\n")
            output.flush()
            print(json.dumps(record, sort_keys=True))


if __name__ == "__main__":
    main()
