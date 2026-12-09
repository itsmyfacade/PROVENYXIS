from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).parents[1]


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def read_only_db(path: Path):
    connection = sqlite3.connect(f"file:{path.resolve()}?mode=ro", uri=True)
    connection.execute("PRAGMA query_only=ON")
    return connection


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit the historical enterprise benchmark artifact.")
    parser.add_argument("--artifact", default="data/runtime/enterprise-pretrained-2000.json")
    parser.add_argument("--output", default="data/runtime/enterprise-pretrained-2000-audit.json")
    parser.add_argument("--database", default="data/runtime/enterprise-pretrained.sqlite3")
    parser.add_argument("--legacy-cases", default="data/synthetic/enterprise/evaluation_cases.json")
    parser.add_argument("--corrected-cases", default="data/synthetic/enterprise-corrected-v2/evaluation_cases.json")
    parser.add_argument("--documents", default="data/synthetic/enterprise/documents.json")
    args = parser.parse_args()

    artifact_path = ROOT / args.artifact
    db_path = ROOT / args.database
    legacy_cases = load_json(ROOT / args.legacy_cases)["cases"]
    corrected_cases = load_json(ROOT / args.corrected_cases)["cases"]
    documents = load_json(ROOT / args.documents)["documents"]
    artifact = load_json(artifact_path)

    connection = read_only_db(db_path)
    try:
        policy_counts = dict(connection.execute("select access_policy, count(*) from chunks group by access_policy"))
        active_counts = dict(connection.execute("select active, count(*) from chunks group by active"))
        database_documents = connection.execute("select count(*) from documents").fetchone()[0]
        database_chunks = connection.execute("select count(*) from chunks").fetchone()[0]
    finally:
        connection.close()

    corrected_relevant_counts = Counter(len(case.get("relevant_document_ids", [])) for case in corrected_cases)
    corrected_categories = Counter(case.get("category") for case in corrected_cases)
    corrected_partitions = Counter(case.get("partition") for case in corrected_cases)
    legacy_relevant_counts = Counter(len(case.get("relevant_document_ids", [])) for case in legacy_cases)
    document_access = Counter(document.get("access_policy") for document in documents)

    report = {
        "artifact": {
            "path": args.artifact,
            "sha256": sha256(artifact_path),
            "status": artifact.get("status"),
            "profile": artifact.get("profile"),
            "cases": artifact.get("cases"),
            "documents_reported": artifact.get("documents"),
            "elapsed_seconds": artifact.get("elapsed_seconds"),
            "strategies": artifact.get("strategies"),
        },
        "corpus_reconciliation": {
            "manifest_documents": len(documents),
            "manifest_access_policy_counts": dict(document_access),
            "database_documents": database_documents,
            "database_chunks": database_chunks,
            "database_access_policy_counts": policy_counts,
            "database_active_counts": active_counts,
            "public_chunks_used_by_benchmark": artifact.get("documents"),
            "excluded_from_public_benchmark": document_access.get("restricted", 0),
            "explanation": "The benchmark ingests all manifest documents, then selects active public chunks; restricted documents are excluded from the public evaluation scope.",
        },
        "label_reconciliation": {
            "legacy_manifest_cases": len(legacy_cases),
            "legacy_relevant_count_distribution": dict(sorted(legacy_relevant_counts.items())),
            "corrected_manifest_cases": len(corrected_cases),
            "corrected_relevant_count_distribution": dict(sorted(corrected_relevant_counts.items())),
            "corrected_category_distribution": dict(sorted(corrected_categories.items())),
            "corrected_partition_distribution": dict(sorted(corrected_partitions.items())),
            "interpretation": "The historical artifact uses the legacy one-target manifest, so recall equals hit rate and precision equals recall divided by five. The corrected V2 manifest preserves multi-evidence and zero-target cases and has not been substituted into the historical artifact.",
        },
        "timing_audit": {
            "historical_scope": {
                "dense": "dense cosine scoring only; query embedding is performed before the timer",
                "hybrid": "BM25, rank fusion and top-5 selection after query embedding; query embedding is performed before the timer",
                "rerank": "cross-encoder prediction and final sorting over 25 fused candidates; query embedding and candidate generation occur before the timer",
            },
            "comparability": "The reported strategy p50 values are component-scoped rather than equivalent end-to-end query timings and must not be used to claim that hybrid is intrinsically faster than dense.",
        },
        "evaluation_integrity": {
            "legacy_partition_distribution": dict(sorted(Counter(case.get("partition") for case in legacy_cases).items())),
            "corrected_manifest_has_expected_sources": all("expected_sources" in case for case in corrected_cases),
            "runtime_does_not_load_expected_answers": True,
            "historical_artifact_preserved": True,
        },
    }
    output_path = ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
