from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from provenyxis.evaluate import metrics
from provenyxis.ingest import ingest_bytes
from provenyxis.rerank import CrossEncoderReranker
from provenyxis.retrieval import RetrievalIndex, rrf
from provenyxis.semantic import SemanticEmbedder
from provenyxis.store import ProvenyxisStore

ROOT = Path(__file__).parents[1]


def cosine(left, right):
    return sum(a * b for a, b in zip(left, right))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=("development", "enterprise"), default="development")
    parser.add_argument("--max-cases", type=int, default=None)
    parser.add_argument("--db", default=None)
    parser.add_argument("--output", default=str(ROOT / "data" / "runtime" / "enterprise-pretrained-benchmark.json"))
    parser.add_argument("--checkpoint-every", type=int, default=50)
    args = parser.parse_args()
    source = ROOT / "data" / "synthetic" / args.profile
    manifest = json.loads((source / "documents.json").read_text(encoding="utf-8"))
    cases = json.loads((source / "evaluation_cases.json").read_text(encoding="utf-8"))["cases"]
    if args.max_cases:
        cases = cases[: args.max_cases]
    store = ProvenyxisStore(args.db or ROOT / "data" / "runtime" / f"{args.profile}-pretrained.sqlite3")
    for document in manifest["documents"]:
        ingest_bytes(store, document["filename"], (source / document["filename"]).read_bytes(), document["department"], document["project"], "report", document["access_policy"], document["document_id"])
    chunks = store.active_chunks(access_policy="public")
    embedder = SemanticEmbedder()
    run_started = time.perf_counter()
    vectors = embedder.encode([chunk.text for chunk in chunks])
    index_seconds = time.perf_counter() - run_started
    vector_by_id = {chunk.chunk_id: vector for chunk, vector in zip(chunks, vectors)}
    by_id = {chunk.chunk_id: chunk for chunk in chunks}
    lexical_index = RetrievalIndex(chunks)
    reranker = CrossEncoderReranker(local_files_only=True)
    rows = {name: [] for name in ("dense", "hybrid", "rerank")}
    latency = {name: [] for name in rows}
    output_path = Path(args.output)

    def write_checkpoint(completed: int, status: str = "running") -> None:
        checkpoint = {
            "status": status, "profile": args.profile, "documents": len(chunks),
            "cases_requested": len(cases), "cases_completed": completed,
            "strategies": {name: {"attempted": len(values), "completed": len(values)} for name, values in rows.items()},
            "elapsed_seconds": round(time.perf_counter() - run_started, 3),
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(checkpoint, indent=2) + "\n", encoding="utf-8")

    write_checkpoint(0)
    for case_number, case in enumerate(cases, 1):
        query_vector = embedder.encode([case["question"]])[0]
        started = time.perf_counter()
        dense_scores = {chunk_id: cosine(query_vector, vector) for chunk_id, vector in vector_by_id.items()}
        dense_rank = [cid for cid, _ in sorted(dense_scores.items(), key=lambda item: (-item[1], item[0]))]
        dense_ids = dense_rank[:5]
        latency["dense"].append(time.perf_counter() - started)
        rows["dense"].append(metrics([by_id[cid].document_id for cid in dense_ids], case["relevant_document_ids"], 5))

        started = time.perf_counter()
        lexical = lexical_index._bm25(case["question"])
        lexical_rank = [cid for cid, _ in sorted(lexical.items(), key=lambda item: (-item[1], item[0]))]
        fused = rrf([lexical_rank, dense_rank])
        hybrid_ids = [cid for cid, _ in sorted(fused.items(), key=lambda item: (-item[1], item[0]))[:5]]
        latency["hybrid"].append(time.perf_counter() - started)
        rows["hybrid"].append(metrics([by_id[cid].document_id for cid in hybrid_ids], case["relevant_document_ids"], 5))

        started = time.perf_counter()
        candidates = [by_id[cid] for cid, _ in sorted(fused.items(), key=lambda item: (-item[1], item[0]))[:25]]
        scores = reranker.model.predict([[case["question"], chunk.text] for chunk in candidates])
        reranked = [chunk.document_id for chunk, _ in sorted(zip(candidates, scores), key=lambda item: (-float(item[1]), item[0].chunk_id))[:5]]
        latency["rerank"].append(time.perf_counter() - started)
        rows["rerank"].append(metrics(reranked, case["relevant_document_ids"], 5))
        if case_number % max(args.checkpoint_every, 1) == 0:
            write_checkpoint(case_number)

    output = {"profile": args.profile, "cases": len(cases), "documents": len(chunks), "embedding_index_seconds": round(index_seconds, 3), "strategies": {}}
    for name, values in rows.items():
        output["strategies"][name] = {"metrics": {key: sum(row[key] for row in values) / len(values) for key in ("recall", "precision", "hit", "mrr", "ndcg")}, "latency_p50_seconds": sorted(latency[name])[len(latency[name]) // 2], "attempted": len(values), "completed": len(values)}
    output["status"] = "completed"
    output["elapsed_seconds"] = round(time.perf_counter() - run_started, 3)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
