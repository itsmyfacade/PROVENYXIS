import asyncio
from pathlib import Path

from starlette.requests import Request

from provenyxis import api
from provenyxis.business import legal_analysis
from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore


def request(headers=None, body=b""):
    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}
    return Request({"type": "http", "headers": [(key.lower().encode(), value.encode()) for key, value in (headers or {}).items()]}, receive)


def test_project_registry_migrates_without_changing_document_identity(tmp_path):
    store = ProvenyxisStore(tmp_path / "ux.sqlite3")
    created = ingest_bytes(store, "legacy.txt", b"Legacy source", "finance", "demo", "report", "public")
    document_id = store.list_documents()[0]["document_id"]
    assert store.list_projects()[0]["name"] == "demo"
    renamed = store.rename_project("demo", "operations")
    assert renamed["name"] == "operations"
    assert store.get_document(document_id)["project"] == "operations"
    assert store.get_document(document_id)["document_id"] == document_id == created["document_id"]


def test_document_listing_enforces_access_policy(tmp_path):
    store = ProvenyxisStore(tmp_path / "access.sqlite3")
    ingest_bytes(store, "public.txt", b"Public", "finance", "public-project", "report", "public")
    ingest_bytes(store, "secret.txt", b"Secret", "finance", "private-project", "report", "restricted")
    assert {item["filename"] for item in store.list_documents("public")} == {"public.txt"}
    assert {item["filename"] for item in store.list_documents("restricted")} == {"public.txt", "secret.txt"}


def test_api_upload_uses_workspace_defaults_when_metadata_is_omitted(tmp_path):
    original_store = api.store
    try:
        api.store = ProvenyxisStore(tmp_path / "upload.sqlite3")
        result = asyncio.run(api.upload_document(request({"x-filename": "direct.txt"}, b"workspace source")))
        document = api.store.get_document(result["document_id"])
        assert document["project"] == "Workspace sources"
        assert document["department"] == "General"
    finally:
        api.store = original_store


def test_legal_diff_returns_source_linked_changes(tmp_path):
    store = ProvenyxisStore(tmp_path / "legal.sqlite3")
    first = ingest_bytes(store, "agreement.md", b"Renewal is 30 days.\n", "legal", "contracts", "contract", "public", document_id="agreement-1")
    second = ingest_bytes(store, "agreement.md", b"Renewal is 60 days.\n", "legal", "contracts", "contract", "public", document_id="agreement-1")
    result = legal_analysis(store, "agreement-1", first["version_id"], second["version_id"])
    assert result["added"][0]["source"]["filename"] == "agreement.md"
    assert result["removed"][0]["document_id"] == "agreement-1"


def test_benchmark_endpoint_explains_read_only_empty_state(monkeypatch, tmp_path):
    original_store = api.store
    try:
        api.store = ProvenyxisStore(tmp_path / "benchmark.sqlite3")
        monkeypatch.setenv("PROVENYXIS_RUNTIME_DIR", str(tmp_path / "empty-runtime"))
        result = api.benchmarks(request())
        assert result["artifacts"] == []
        assert result["read_only"] is True
        assert "persisted" in result["message"]
    finally:
        api.store = original_store


def test_standard_api_and_ui_do_not_reference_route_home_research():
    html = (Path(__file__).parents[1] / "frontend" / "index.html").read_text(encoding="utf-8").lower()
    assert "route-home" not in html
    assert "route_home" not in html
