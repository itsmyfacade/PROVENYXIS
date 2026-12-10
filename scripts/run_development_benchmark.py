from __future__ import annotations

import json
from pathlib import Path

from provenyxis.evaluate import evaluate
from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore

ROOT = Path(__file__).parents[1]
GENERATED = ROOT / "data" / "synthetic" / "development"
RUNTIME = ROOT / "data" / "runtime"


def main():
    manifest = json.loads((GENERATED / "documents.json").read_text(encoding="utf-8"))
    cases = json.loads(
        (GENERATED / "evaluation_cases.json").read_text(encoding="utf-8")
    )["cases"]
    store = ProvenyxisStore(RUNTIME / "development-benchmark.sqlite3")
    for document in manifest["documents"]:
        payload = (GENERATED / document["filename"]).read_bytes()
        ingest_bytes(
            store,
            document["filename"],
            payload,
            document["department"],
            document["project"],
            "report",
            "public",
            document["document_id"],
        )
    chunks = store.active_chunks()
    partitions = {}
    for case in cases:
        partitions[case["partition"]] = partitions.get(case["partition"], 0) + 1
    results = {}
    for mode in ("bm25", "dense", "hybrid"):
        rows = evaluate(cases, chunks, mode, 5)
        results[mode] = {
            "cases": len(rows),
            "completed": len(rows),
            "failed": 0,
            "blocked": 0,
            "metrics": {
                name: sum(row[name] for row in rows) / len(rows)
                for name in ("recall", "precision", "hit", "mrr", "ndcg")
            },
        }
    output = {
        "dataset": manifest["dataset"],
        "documents": len(manifest["documents"]),
        "cases": len(cases),
        "partitions": partitions,
        "strategies": results,
    }
    (RUNTIME / "development-benchmark.json").write_text(
        json.dumps(output, indent=2), encoding="utf-8"
    )
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
