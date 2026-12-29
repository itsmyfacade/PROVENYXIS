from provenyxis.business import finance_analysis, legal_analysis
from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore


def test_finance_analysis_uses_extracted_values_and_provenance(tmp_path):
    store = ProvenyxisStore(tmp_path / "finance.sqlite3")
    ingest_bytes(
        store,
        "northstar-budget.txt",
        b"Project Northstar budget is 120000 USD. Actual spend is 105000 USD. Forecast is 118000 USD.",
        project="northstar",
        department="finance",
    )
    ingest_bytes(
        store,
        "northstar-invoices.csv",
        b"invoice_id,amount,status\nINV-001,15000,approved\nINV-002,9000,pending\n",
        project="northstar",
        department="finance",
    )
    result = finance_analysis(store, project="northstar", department="finance")
    assert result["variance"] == "-15000"
    assert result["facts"]["budget"][0]["value"] == "120000"
    assert result["invoices"][0]["invoice_id"] == "INV-001"
    assert result["facts"]["actual"][0]["chunk_id"]
    assert result["facts"]["budget"][0]["source"]["filename"] == "northstar-budget.txt"


def test_finance_analysis_extracts_budget_authority_comparison(tmp_path):
    store = ProvenyxisStore(tmp_path / "nasa.sqlite3")
    ingest_bytes(
        store,
        "NASA_FY2026_Budget_Briefing.txt",
        b"FY 2025 enacted\n$24,838.3M\nFY 2026 request\n$18,809.1M\nRequested funding is $6,029.2M below FY 2025 enacted funding.",
        department="finance",
        project="public-records",
    )
    result = finance_analysis(store, project="public-records")
    comparison = result["budget_comparisons"][0]
    assert comparison["fy2025_enacted"] == "24838.3"
    assert comparison["fy2026_requested"] == "18809.1"
    assert comparison["decrease"] == "6029.2"
    assert comparison["decrease_percent"] == "24.3"
    assert comparison["source"]["filename"] == "NASA_FY2026_Budget_Briefing.txt"
    assert "actual expenditure" in " ".join(result["warnings"])


def test_legal_analysis_compares_versioned_extracted_chunks(tmp_path):
    store = ProvenyxisStore(tmp_path / "legal.sqlite3")
    first = ingest_bytes(store, "vendor-agreement.md", b"# Agreement\nRenewal date: 2030-06-30.\nNotice period: 60 days.\n", document_id="contract-1", department="legal", project="northstar")
    second = ingest_bytes(store, "vendor-agreement.md", b"# Agreement\nRenewal date: 2031-06-30.\nNotice period: 90 days.\nAudit clause added.\n", document_id="contract-1", department="legal", project="northstar")
    result = legal_analysis(store, "contract-1", first["version_id"], second["version_id"])
    added = "\n".join(item["text"] for item in result["added"])
    removed = "\n".join(item["text"] for item in result["removed"])
    assert "2031-06-30" in added and "90 days" in added
    assert "2030-06-30" in removed and "60 days" in removed
    assert result["source_references"]
    assert result["requires_human_review"] is True
