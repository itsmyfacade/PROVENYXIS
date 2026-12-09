from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from atlas.evaluate import metrics
from atlas.ingest import ingest_bytes
from atlas.retrieval import RetrievalIndex
from atlas.store import AtlasStore

ROOT = Path(__file__).parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("bm25", "dense", "hybrid", "all"), default="all")
    args = parser.parse_args()
    source = ROOT / "data" / "synthetic" / "enterprise"
    corrected = ROOT / "data" / "synthetic" / "enterprise-corrected-v2" / "evaluation_cases.json"
    manifest = json.loads((source / "documents.json").read_text(encoding="utf-8"))
    cases = json.loads(corrected.read_text(encoding="utf-8"))["cases"]
    with tempfile.TemporaryDirectory(prefix="atlas-corrected-") as temp:
        store = AtlasStore(Path(temp) / "benchmark.sqlite3")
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
        eligible = [
            case
            for case in cases
            if case["relevant_document_ids"]
            and not case.get("ocr_required")
            and not case.get("authorization_required")
        ]
        blocked = sum(bool(case.get("ocr_required")) for case in cases)
        excluded = sum(not case["relevant_document_ids"] for case in cases)
        unauthorized = sum(bool(case.get("authorization_required")) for case in cases)
        modes = ("bm25", "dense", "hybrid") if args.mode == "all" else (args.mode,)
        index = RetrievalIndex(chunks)
        output = {
            "dataset": "synthetic-atlas-enterprise-corrected-v2",
            "cases": len(cases),
            "eligible_answerable_non_ocr": len(eligible),
            "blocked_ocr": blocked,
            "excluded_insufficient_evidence": excluded,
            "excluded_authorization": unauthorized,
            "strategies": {},
        }
        for mode in modes:
            rows = []
            for case in eligible:
                ranked = [
                    result.chunk.document_id
                    for result in index.search(case["question"], mode, 5)
                ]
                rows.append(metrics(ranked, case["relevant_document_ids"], 5))
            output["strategies"][mode] = {
                "attempted": len(rows),
                "completed": len(rows),
                "failed": 0,
                "blocked": 0,
                "metric_denominator": len(rows),
                "metrics": {
                    name: sum(row[name] for row in rows) / len(rows)
                    for name in ("recall", "precision", "hit", "mrr", "ndcg")
                },
            }
        print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
