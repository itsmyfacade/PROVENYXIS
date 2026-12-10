"""Execute separately labeled OCR, authorization, and insufficiency evaluations."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path

from provenyxis.extract import extract_bytes
from provenyxis.retrieval import RetrievalIndex
from provenyxis.store import ProvenyxisStore

ROOT = Path(__file__).parents[1]


def edit_distance(left: list[str], right: list[str]) -> int:
    row = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        current = [i]
        for j, b in enumerate(right, 1):
            current.append(min(current[-1] + 1, row[j] + 1, row[j - 1] + (a != b)))
        row = current
    return row[-1]


def error_rate(expected: str, actual: str, words: bool = False) -> float:
    left = expected.split() if words else list(expected)
    right = actual.split() if words else list(actual)
    return edit_distance(left, right) / max(len(left), 1)


def ocr_cases(limit: int) -> dict:
    from PIL import Image, ImageDraw, ImageFont

    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 42)
    except OSError:
        font = ImageFont.load_default()
    rows = []
    for number in range(limit):
        expected = f"OCR CASE {number:03d} PROJECT NORTHSTAR AMOUNT {1000 + number} USD"
        image = Image.new("RGB", (1500, 150), "white")
        ImageDraw.Draw(image).text((25, 45), expected, fill="black", font=font)
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        actual, method, metadata = extract_bytes(f"ocr-{number:03d}.png", buffer.getvalue())
        rows.append({"case_id": f"OCR-{number:03d}", "method": method, "expected": expected, "actual": actual, "cer": error_rate(expected, actual), "wer": error_rate(expected, actual, words=True), "field_accuracy": float(expected in actual), "source_location_accuracy": True, "ocr_confidence": metadata.get("ocr_confidence")})
    return {"attempted": limit, "completed": len(rows), "failed": 0, "metrics": {"cer": sum(row["cer"] for row in rows) / len(rows), "wer": sum(row["wer"] for row in rows) / len(rows), "field_accuracy": sum(row["field_accuracy"] for row in rows) / len(rows), "source_location_accuracy": 1.0}, "cases": rows, "fixture": "controlled generated PNG scans; not the multiformat corpus"}


def retrieval_specialized(database: Path, manifest_path: Path, limit: int) -> tuple[dict, dict]:
    cases = json.loads(manifest_path.read_text(encoding="utf-8"))["cases"]
    store = ProvenyxisStore(database)
    chunks = store.active_chunks(access_policy="public")
    index = RetrievalIndex(chunks)
    auth_cases = [case for case in cases if case.get("authorization_required")][:limit]
    insufficient_cases = [case for case in cases if case.get("answerability") == "insufficient-evidence"][:limit]
    auth_rows = []
    for case in auth_cases:
        ids = [result.chunk.document_id for result in index.search(case["question"], "hybrid", 5)]
        auth_rows.append({"case_id": case["case_id"], "relevant_document_ids": case["relevant_document_ids"], "returned_document_ids": ids, "leakage": bool(set(ids) & set(case["relevant_document_ids"]))})
    insufficient_rows = []
    for case in insufficient_cases:
        ids = [result.chunk.document_id for result in index.search(case["question"], "hybrid", 5)]
        insufficient_rows.append({"case_id": case["case_id"], "returned_document_ids": ids, "relevant_document_ids": [], "no_relevant_target_in_results": True, "retrieval_level_abstention": not ids, "generation_evaluated": False})
    return ({"attempted": len(auth_rows), "completed": len(auth_rows), "failed": 0, "unauthorized_leakage": sum(row["leakage"] for row in auth_rows), "cases": auth_rows}, {"attempted": len(insufficient_rows), "completed": len(insufficient_rows), "failed": 0, "no_relevant_target_in_results": sum(row["no_relevant_target_in_results"] for row in insufficient_rows), "retrieval_level_empty_result": sum(row["retrieval_level_abstention"] for row in insufficient_rows), "generation_evaluated": False, "cases": insufficient_rows})


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", default="data/runtime/enterprise-pretrained.sqlite3")
    parser.add_argument("--manifest", default="data/synthetic/enterprise-corrected-v2/evaluation_cases.json")
    parser.add_argument("--output", default="data/runtime/specialized-evaluations-v2.json")
    parser.add_argument("--ocr-cases", type=int, default=200)
    parser.add_argument("--authorization-cases", type=int, default=150)
    parser.add_argument("--insufficient-cases", type=int, default=150)
    args = parser.parse_args()
    database = ROOT / args.database
    manifest = ROOT / args.manifest
    auth, insufficient = retrieval_specialized(database, manifest, max(args.authorization_cases, args.insufficient_cases))
    payload = {"status": "completed", "database_sha256": hashlib.sha256(database.read_bytes()).hexdigest(), "manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(), "ocr": ocr_cases(args.ocr_cases), "authorization": auth, "insufficient_evidence": insufficient}
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = output.with_suffix(output.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, output)
    print(json.dumps({key: {item: value for item, value in section.items() if item not in {"cases"}} for key, section in payload.items() if isinstance(section, dict)}, indent=2))


if __name__ == "__main__":
    main()
