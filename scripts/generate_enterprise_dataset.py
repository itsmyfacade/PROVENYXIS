from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

ROOT = Path(__file__).parents[1]
SEED = 20261207
PROFILES = {
    "smoke": (25, 50),
    "development": (100, 150),
    "enterprise": (1500, 2500),
    "stress": (10000, 15000),
}
DOMAINS = [
    "finance",
    "legal",
    "project-controls",
    "procurement",
    "operations",
    "executive",
]
PERIODS = (
    [f"2026-Q{q}" for q in range(1, 5)]
    + [f"2027-Q{q}" for q in range(1, 5)]
    + [f"2028-Q{q}" for q in range(1, 5)]
)
CATEGORIES = [
    "direct-evidence",
    "semantic-paraphrase",
    "cross-document",
    "financial-calculation",
    "version-temporal",
    "ocr-dependent",
    "conflicting-evidence",
    "insufficient-evidence",
    "authorization",
    "adversarial",
]
CATEGORY_COUNTS = dict(
    zip(CATEGORIES, [500, 350, 350, 300, 250, 200, 150, 150, 150, 100])
)


def build_documents(count: int, output: Path):
    projects = [f"Project-{index:02d}" for index in range(50)]
    documents = []
    for index in range(count):
        project = projects[index % len(projects)]
        period = PERIODS[index % len(PERIODS)]
        domain = DOMAINS[index % len(DOMAINS)]
        amount = 100_000 + index * 125
        filename = f"{index:05d}-{project.lower()}-{period.lower()}-{domain}.txt"
        text = f"Synthetic enterprise record {index}. Project {project}. Domain {domain}. Reporting period {period}. Approved budget {amount}. Actual spend {amount - 5000}. Vendor V-{index % 80:03d}. Contract C-{index % 120:04d}."
        (output / filename).write_text(text, encoding="utf-8")
        documents.append(
            {
                "document_id": f"enterprise-{index:05d}",
                "filename": filename,
                "project": project,
                "period": period,
                "domain": domain,
                "department": "finance" if domain == "finance" else domain,
                "answer": amount,
                "access_policy": "restricted" if index % 37 == 0 else "public",
                "version": 1 if index % 11 else 2,
            }
        )
    return documents


def build_cases(documents, count: int, partition_sizes):
    cases = []
    seen = set()
    weighted = [
        category for category, target in CATEGORY_COUNTS.items() for _ in range(target)
    ]
    for index in range(count):
        document = documents[index % len(documents)]
        category = weighted[index % len(weighted)]
        question = f"Case {index:05d}: identify the {category} evidence for {document['project']} in {document['period']} ({document['domain']})."
        if question in seen:
            raise RuntimeError(f"duplicate generated question: {question}")
        seen.add(question)
        if index < partition_sizes[0]:
            partition = "development"
        elif index < partition_sizes[0] + partition_sizes[1]:
            partition = "validation"
        else:
            partition = "heldout"
        answerability = (
            "insufficient-evidence"
            if category == "insufficient-evidence"
            else "answerable"
        )
        cases.append(
            {
                "case_id": f"CASE-{index:05d}",
                "question": question,
                "category": category,
                "tags": [document["domain"], document["period"], category],
                "difficulty": "hard"
                if category in {"cross-document", "adversarial", "conflicting-evidence"}
                else "medium",
                "project": document["project"],
                "department": document["department"],
                "reporting_period": document["period"],
                "authorization_context": "restricted-reader"
                if document["access_policy"] == "restricted"
                else "public-reader",
                "relevant_document_ids": [document["document_id"]],
                "expected_source": {
                    "filename": document["filename"],
                    "period": document["period"],
                },
                "expected_answer": document["answer"]
                if answerability == "answerable"
                else None,
                "answerability": answerability,
                "expected_abstention": answerability != "answerable",
                "partition": partition,
                "ground_truth_provenance": "synthetic-generator-v1",
            }
        )
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=PROFILES, default="development")
    args = parser.parse_args()
    random.seed(SEED)
    document_count, case_count = PROFILES[args.profile]
    if args.profile == "enterprise":
        partition_sizes = (1500, 500)
    elif args.profile == "stress":
        partition_sizes = (7500, 2500)
    else:
        partition_sizes = (case_count * 4 // 5, 0)
    output = ROOT / "data" / "synthetic" / args.profile
    output.mkdir(parents=True, exist_ok=True)
    documents = build_documents(document_count, output)
    cases = build_cases(documents, case_count, partition_sizes)
    manifest = {
        "dataset": f"synthetic-provenyxis-{args.profile}-v2",
        "schema_version": "2.0",
        "seed": SEED,
        "profile": args.profile,
        "documents": documents,
    }
    (output / "documents.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    (output / "evaluation_cases.json").write_text(
        json.dumps(
            {"dataset": manifest["dataset"], "schema_version": "2.0", "cases": cases},
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "profile": args.profile,
                "documents": len(documents),
                "cases": len(cases),
                "partitions": {
                    "development": partition_sizes[0],
                    "validation": partition_sizes[1],
                    "heldout": case_count - sum(partition_sizes),
                },
                "format_note": "deterministic text corpus; format-specific fixtures remain separately validated",
            }
        )
    )


if __name__ == "__main__":
    main()
