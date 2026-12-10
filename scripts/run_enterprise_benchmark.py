from __future__ import annotations

import argparse
import json
from pathlib import Path

from provenyxis.evaluate import evaluate
from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore

ROOT = Path(__file__).parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--profile", choices=("development", "enterprise"), default="enterprise"
    )
    parser.add_argument(
        "--mode", choices=("bm25", "dense", "hybrid", "all"), default="all"
    )
    parser.add_argument("--skip-ingest", action="store_true")
    args = parser.parse_args()
    source = ROOT / "data" / "synthetic" / args.profile
    runtime = ROOT / "data" / "runtime"
    manifest = json.loads((source / "documents.json").read_text(encoding="utf-8"))
    cases = json.loads((source / "evaluation_cases.json").read_text(encoding="utf-8"))[
        "cases"
    ]
    store = ProvenyxisStore(runtime / f"{args.profile}-benchmark.sqlite3")
    if not args.skip_ingest:
        for document in manifest["documents"]:
            ingest_bytes(
                store,
                document["filename"],
                (source / document["filename"]).read_bytes(),
                document["department"],
                document["project"],
                "report",
                document["access_policy"],
                document["document_id"],
            )
    chunks = store.active_chunks(access_policy="public")
    results = {}
    modes = ("bm25", "dense", "hybrid") if args.mode == "all" else (args.mode,)
    for mode in modes:
        rows = evaluate(cases, chunks, mode, 5)
        results[mode] = {
            "attempted": len(cases),
            "completed": len(rows),
            "failed": 0,
            "blocked": 0,
            "metrics": {
                name: sum(row[name] for row in rows) / len(rows)
                for name in ("recall", "precision", "hit", "mrr", "ndcg")
            },
        }
        checkpoint = {
            "dataset": manifest["dataset"],
            "profile": args.profile,
            "documents": len(manifest["documents"]),
            "cases": len(cases),
            "strategies": {mode: results[mode]},
        }
        (runtime / f"{args.profile}-benchmark-{mode}.json").write_text(
            json.dumps(checkpoint, indent=2), encoding="utf-8"
        )
    output = {
        "dataset": manifest["dataset"],
        "profile": args.profile,
        "documents": len(manifest["documents"]),
        "cases": len(cases),
        "strategies": results,
    }
    (runtime / f"{args.profile}-benchmark.json").write_text(
        json.dumps(output, indent=2), encoding="utf-8"
    )
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
