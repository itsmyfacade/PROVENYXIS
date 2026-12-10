from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from pathlib import Path

from provenyxis.evaluate import metrics
from provenyxis.ingest import ingest_bytes
from provenyxis.retrieval import RetrievalIndex
from provenyxis.store import ProvenyxisStore

ROOT = Path(__file__).parents[1]


def write_atomic(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def progress(message: str) -> None:
    print(f"[corrected-benchmark] {message}", file=sys.stderr, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("bm25", "dense", "hybrid", "all"), default="all")
    parser.add_argument("--max-cases", type=int, default=None)
    parser.add_argument("--output", default=None)
    parser.add_argument("--checkpoint-every", type=int, default=25)
    parser.add_argument("--database", default=None, help="existing PROVENYXIS SQLite database; skips corpus re-ingestion")
    args = parser.parse_args()
    started = time.perf_counter()
    source = ROOT / "data" / "synthetic" / "enterprise"
    corrected = ROOT / "data" / "synthetic" / "enterprise-corrected-v2" / "evaluation_cases.json"
    output_path = Path(args.output) if args.output else None
    if output_path and not output_path.is_absolute():
        output_path = ROOT / output_path
    progress("loading manifests")
    manifest = json.loads((source / "documents.json").read_text(encoding="utf-8"))
    cases = json.loads(corrected.read_text(encoding="utf-8"))["cases"]
    if args.max_cases:
        cases = cases[: args.max_cases]
    if args.database:
        progress(f"opening existing database {args.database}")
        store = ProvenyxisStore(Path(args.database) if Path(args.database).is_absolute() else ROOT / args.database)
        temporary_context = None
    else:
        temporary_context = tempfile.TemporaryDirectory(prefix="provenyxis-corrected-")
        progress(f"initializing temporary index for {len(manifest['documents'])} documents")
        store = ProvenyxisStore(Path(temporary_context.name) / "benchmark.sqlite3")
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
    progress("building retrieval index")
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
        "status": "running",
        "dataset": "synthetic-provenyxis-enterprise-corrected-v2",
        "cases": len(cases),
        "eligible_answerable_non_ocr": len(eligible),
        "blocked_ocr": blocked,
        "excluded_insufficient_evidence": excluded,
        "excluded_authorization": unauthorized,
        "strategies": {},
        "case_results": [],
    }
    if output_path:
        write_atomic(output_path, output)
    for mode in modes:
        rows = []
        progress(f"running {mode} over {len(eligible)} eligible cases")
        for case_number, case in enumerate(eligible, 1):
            try:
                ranked = [result.chunk.document_id for result in index.search(case["question"], mode, 5)]
                metric_row = metrics(ranked, case["relevant_document_ids"], 5)
                metric_row.update({"case_id": case["case_id"], "mode": mode})
                rows.append(metric_row)
                output["case_results"].append(metric_row)
                if output_path and case_number % max(args.checkpoint_every, 1) == 0:
                    output["cases_completed"] = len(output["case_results"])
                    output["elapsed_seconds"] = round(time.perf_counter() - started, 3)
                    write_atomic(output_path, output)
            except Exception as exc:
                output.update({"status": "failed", "failure": {"mode": mode, "case_id": case["case_id"], "error": repr(exc)}})
                if output_path:
                    write_atomic(output_path, output)
                progress(f"failed mode={mode} case={case['case_id']}: {exc!r}")
                raise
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
        if output_path:
            output["cases_completed"] = len(output["case_results"])
            output["elapsed_seconds"] = round(time.perf_counter() - started, 3)
            write_atomic(output_path, output)
        progress(f"completed {mode}")
    output["status"] = "completed"
    output["elapsed_seconds"] = round(time.perf_counter() - started, 3)
    output.pop("case_results", None)
    if output_path:
        write_atomic(output_path, output)
    if temporary_context is not None:
        temporary_context.cleanup()
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
