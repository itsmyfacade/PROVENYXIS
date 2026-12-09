import json
from pathlib import Path

from atlas.evaluate import evaluate
from atlas.store import AtlasStore

store = AtlasStore(Path(__file__).parents[1] / "data/runtime/atlas.sqlite3")
chunks = store.active_chunks()
budget = next((c for c in chunks if c.source.filename == "finance_budget.txt"), None)
if budget is None:
    raise SystemExit("run scripts/generate_fixtures.py first")
cases = [
    {
        "case_id": "FIN-001",
        "question": "What is the budget forecast?",
        "relevant_document_ids": [budget.document_id],
    }
]
rows = evaluate(cases, chunks, "hybrid", 5)
out = {
    "dataset": "synthetic-atlas-v1",
    "cases": len(rows),
    "mode": "hybrid",
    "results": rows,
}
Path("data/runtime/benchmark.json").write_text(
    json.dumps(out, indent=2), encoding="utf-8"
)
print(json.dumps(out, indent=2))
