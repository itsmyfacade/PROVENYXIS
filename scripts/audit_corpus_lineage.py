"""Audit exact evidence lineage between research and multiformat SQLite stores."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from collections import defaultdict
from pathlib import Path


def rows(path: Path) -> list[dict]:
    with sqlite3.connect(path) as db:
        return [
            {
                "document_id": row[0],
                "filename": json.loads(row[1] or "{}").get("filename"),
                "content_hash": row[2],
                "text": row[3],
            }
            for row in db.execute("SELECT document_id, source_json, content_hash, text FROM chunks")
        ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--research", required=True)
    parser.add_argument("--multiformat", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    research = rows(Path(args.research))
    multiformat = rows(Path(args.multiformat))
    by_hash: defaultdict[str, list[dict]] = defaultdict(list)
    by_text: defaultdict[str, list[dict]] = defaultdict(list)
    for row in multiformat:
        by_hash[row["content_hash"]].append(row)
        by_text[row["text"]].append(row)
    mappings = []
    unmapped = []
    for row in research:
        candidates = by_hash.get(row["content_hash"], [])
        method = "content_hash"
        if not candidates:
            candidates = by_text.get(row["text"], [])
            method = "exact_text"
        if len(candidates) == 1:
            mappings.append({"research": row, "multiformat": candidates[0], "method": method})
        else:
            unmapped.append({"research": row, "candidate_count": len(candidates), "reason": "no exact identity" if not candidates else "ambiguous exact identity"})
    payload = {
        "status": "completed",
        "research_database": str(Path(args.research)),
        "multiformat_database": str(Path(args.multiformat)),
        "research_chunks": len(research),
        "multiformat_chunks": len(multiformat),
        "exact_mappings": len(mappings),
        "unmapped": len(unmapped),
        "mapping_methods": {method: sum(item["method"] == method for item in mappings) for method in ("content_hash", "exact_text")},
        "research_sha256": hashlib.sha256(Path(args.research).read_bytes()).hexdigest(),
        "multiformat_sha256": hashlib.sha256(Path(args.multiformat).read_bytes()).hexdigest(),
        "mappings": mappings,
        "unmapped_cases": unmapped,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    temporary.replace(output)
    print(json.dumps({key: payload[key] for key in ("status", "research_chunks", "multiformat_chunks", "exact_mappings", "unmapped", "mapping_methods")}, indent=2))


if __name__ == "__main__":
    main()
