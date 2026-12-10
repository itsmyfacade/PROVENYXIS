from pathlib import Path

from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore

ROOT = Path(__file__).parents[1]
store = ProvenyxisStore(ROOT / "data/runtime/provenyxis.sqlite3")
fixtures = [
    (
        "finance_budget.txt",
        b"Project Northstar budget is 120000. Actual spend is 105000. Forecast remains 118000.",
        "finance",
    ),
    (
        "legal_contract.md",
        b"Vendor agreement renews on 2030-06-30. Notice is required 60 days before renewal.",
        "legal",
    ),
    (
        "finance_invoice.csv",
        b"invoice_id,amount,status\nINV-001,15000,approved\nINV-002,9000,pending\n",
        "finance",
    ),
]
for name, payload, department in fixtures:
    print(
        ingest_bytes(store, name, payload, department, "provenyxis", "synthetic", "public")
    )
