"""Run corrected-v2 pretrained retrieval with durable, resumable case results."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

from provenyxis.evaluate import metrics
from provenyxis.rerank import CrossEncoderReranker
from provenyxis.retrieval import RetrievalIndex, rrf
from provenyxis.semantic import SemanticEmbedder
from provenyxis.store import ProvenyxisStore

ROOT = Path(__file__).parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default="data/synthetic/enterprise-corrected-v2/evaluation_cases.json")
    parser.add_argument("--database", default="data/runtime/enterprise-pretrained.sqlite3")
    parser.add_argument("--output", default="data/runtime/corrected-pretrained-2000.json")
    parser.add_argument("--max-cases", type=int, default=2000)
    parser.add_argument("--checkpoint-every", type=int, default=25)
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()
    manifest_path = ROOT / args.manifest
    database_path = ROOT / args.database
    output_path = ROOT / args.output
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    cases = manifest["cases"][: args.max_cases]
    eligible = [case for case in cases if case.get("answerability") == "answerable" and case.get("relevant_document_ids") and not case.get("ocr_required") and not case.get("authorization_required")]
    fingerprint = {"manifest_sha256": sha256(manifest_path), "database_sha256": sha256(database_path), "dataset": manifest.get("dataset"), "model": "sentence-transformers/all-MiniLM-L6-v2", "reranker": "cross-encoder/ms-marco-MiniLM-L6-v2", "strategies": ["pretrained_dense", "pretrained_hybrid", "pretrained_hybrid_rerank"]}
    if output_path.exists() and not args.fresh:
        output = json.loads(output_path.read_text(encoding="utf-8"))
        if output.get("fingerprint") != fingerprint:
            raise RuntimeError("existing output fingerprint does not match manifest/database/model configuration; use --fresh for a deliberate new artifact")
    else:
        output = {"status": "running", "dataset": manifest.get("dataset"), "cases_selected": len(cases), "eligible_cases": len(eligible), "blocked_ocr": sum(bool(case.get("ocr_required")) for case in cases), "excluded_insufficient_evidence": sum(not case.get("relevant_document_ids") for case in cases), "excluded_authorization": sum(bool(case.get("authorization_required")) for case in cases), "fingerprint": fingerprint, "strategies": {name: {"attempted": 0, "completed": 0, "failed": 0, "blocked": 0, "results": []} for name in fingerprint["strategies"]}, "errors": []}
        atomic_write(output_path, output)
        store = ProvenyxisStore(database_path)
    chunks = store.active_chunks(access_policy="public")
    index = RetrievalIndex(chunks)
    embedder = SemanticEmbedder()
    reranker = CrossEncoderReranker(local_files_only=True)
    vectors = embedder.encode([chunk.text for chunk in chunks])
    vector_by_id = {chunk.chunk_id: vector for chunk, vector in zip(chunks, vectors)}
    by_id = {chunk.chunk_id: chunk for chunk in chunks}
    started = time.perf_counter()

    def save() -> None:
        output["elapsed_seconds"] = round(time.perf_counter() - started, 3)
        output["documents_indexed"] = len(chunks)
        output["status"] = "running"
        atomic_write(output_path, output)

    for case_number, case in enumerate(eligible, 1):
        completed_ids = {row["case_id"] for strategy in output["strategies"].values() for row in strategy["results"]}
        if case["case_id"] in completed_ids:
            continue
        try:
            query_vector = embedder.encode([case["question"]])[0]
            dense_rank = [chunk_id for chunk_id, _ in sorted(((chunk_id, sum(a * b for a, b in zip(query_vector, vector))) for chunk_id, vector in vector_by_id.items()), key=lambda item: (-item[1], item[0]))]
            lexical_scores = index._bm25(case["question"])
            lexical_rank = [chunk_id for chunk_id, _ in sorted(lexical_scores.items(), key=lambda item: (-item[1], item[0]))]
            fused = rrf([lexical_rank, dense_rank])
            hybrid_rank = [chunk_id for chunk_id, _ in sorted(fused.items(), key=lambda item: (-item[1], item[0]))]
            rankings = {
                "pretrained_dense": dense_rank[:5],
                "pretrained_hybrid": hybrid_rank[:5],
            }
            candidates = [by_id[chunk_id] for chunk_id in hybrid_rank[:25]]
            scores = reranker.model.predict([[case["question"], chunk.text] for chunk in candidates], show_progress_bar=False)
            rankings["pretrained_hybrid_rerank"] = [chunk.document_id for chunk, _ in sorted(zip(candidates, scores), key=lambda item: (-float(item[1]), item[0].chunk_id))[:5]]
            for strategy, ranked_chunks in rankings.items():
                ranked_documents = [by_id[chunk_id].document_id if chunk_id in by_id else chunk_id for chunk_id in ranked_chunks]
                row = {"case_id": case["case_id"], "partition": case.get("partition"), "strategy": strategy, "candidate_depth": 25 if strategy.endswith("rerank") else len(ranked_chunks), "result": metrics(ranked_documents, case["relevant_document_ids"], 5)}
                output["strategies"][strategy]["results"].append(row)
                output["strategies"][strategy]["attempted"] += 1
                output["strategies"][strategy]["completed"] += 1
            if case_number % max(args.checkpoint_every, 1) == 0:
                save()
                print(f"[corrected-pretrained] completed case {case_number}/{len(eligible)}", file=sys.stderr, flush=True)
        except Exception as exc:
            output["errors"].append({"case_id": case["case_id"], "error": repr(exc)})
            for strategy in output["strategies"].values():
                strategy["failed"] += 1
            save()
            raise
    for strategy in output["strategies"].values():
        values = [row["result"] for row in strategy["results"]]
        strategy["metrics"] = {name: sum(row[name] for row in values) / len(values) for name in ("recall", "precision", "hit", "mrr", "ndcg")} if values else {}
    output["status"] = "completed"
    output["elapsed_seconds"] = round(time.perf_counter() - started, 3)
    output["total_completed_strategy_evaluations"] = sum(strategy["completed"] for strategy in output["strategies"].values())
    atomic_write(output_path, output)
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
