"""Seed a small, read-only synthetic dataset for the hosted demo."""

from __future__ import annotations

import os
from pathlib import Path

from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore


def main() -> None:
    if os.getenv("PROVENYXIS_PUBLIC_DEMO", "0") != "1":
        return
    store = ProvenyxisStore(Path(os.getenv("PROVENYXIS_DB_PATH", "data/runtime/provenyxis.sqlite3")))
    fixtures = (
        ("demo_budget.txt", b"Project Northstar budget is 120000 USD. Actual spend is 105000 USD. Forecast is 118000 USD.", "finance", "northstar"),
        ("demo_invoice.csv", b"invoice_id,amount,status\nINV-001,15000,approved\nINV-002,9000,pending\n", "finance", "northstar"),
        ("demo_agreement.md", b"# Vendor Agreement\nRenewal date: 2030-06-30. Notice period: 60 days before renewal.\n", "legal", "northstar", "demo-agreement"),
        ("demo_agreement.md", b"# Vendor Agreement\nRenewal date: 2031-06-30. Notice period: 90 days before renewal. Audit clause added.\n", "legal", "northstar", "demo-agreement"),
    )
    for fixture in fixtures:
        filename, payload, department, project, *document_id = fixture
        ingest_bytes(store, filename, payload, department, project, "synthetic-demo", "public", document_id[0] if document_id else None)


if __name__ == "__main__":
    main()
