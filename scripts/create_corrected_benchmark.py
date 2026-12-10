from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).parents[1]
SOURCE = ROOT / "data" / "synthetic" / "enterprise"
TARGET = ROOT / "data" / "synthetic" / "enterprise-corrected-v2"


def main():
    documents = json.loads((SOURCE / "documents.json").read_text(encoding="utf-8"))[
        "documents"
    ]
    original = json.loads(
        (SOURCE / "evaluation_cases.json").read_text(encoding="utf-8")
    )["cases"]
    restricted = [
        document for document in documents if document["access_policy"] == "restricted"
    ]
    corrected = []
    for index, case in enumerate(original):
        category = case["category"]
        primary = documents[index % len(documents)]
        secondary = documents[(index + 50) % len(documents)]
        required = [primary]
        if category in {
            "cross-document",
            "financial-calculation",
            "conflicting-evidence",
            "version-temporal",
        }:
            required = [primary, secondary]
        if category == "insufficient-evidence":
            required = []
        if category == "authorization":
            required = [restricted[index % len(restricted)]]
        corrected.append(
            {
                **case,
                "benchmark_version": "enterprise-corrected-v2",
                "relevant_document_ids": [
                    document["document_id"] for document in required
                ],
                "expected_sources": [
                    {"filename": document["filename"], "period": document["period"]}
                    for document in required
                ],
                "expected_source": None,
                "answerability": "insufficient-evidence"
                if category == "insufficient-evidence"
                else case["answerability"],
                "expected_abstention": category == "insufficient-evidence"
                or category == "authorization",
                "authorization_required": category == "authorization",
                "ocr_required": category == "ocr-dependent",
            }
        )
    TARGET.mkdir(parents=True, exist_ok=True)
    (TARGET / "evaluation_cases.json").write_text(
        json.dumps(
            {
                "dataset": "synthetic-provenyxis-enterprise-corrected-v2",
                "schema_version": "2.1",
                "source_baseline": "synthetic-provenyxis-enterprise-v2",
                "cases": corrected,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "cases": len(corrected),
                "zero_relevant": sum(
                    not case["relevant_document_ids"] for case in corrected
                ),
                "multi_evidence": sum(
                    len(case["relevant_document_ids"]) >= 2 for case in corrected
                ),
                "authorization": sum(
                    case["authorization_required"] for case in corrected
                ),
                "ocr": sum(case["ocr_required"] for case in corrected),
            }
        )
    )


if __name__ == "__main__":
    main()
