from atlas.ingest import ingest_bytes
from atlas.retrieval import search
from atlas.store import AtlasStore


def test_configured_identity_mapping_ignores_client_role(monkeypatch):
    from starlette.requests import Request

    from atlas.auth import access_policy

    monkeypatch.setenv("ATLAS_API_KEY", "local-secret")
    monkeypatch.setenv("ATLAS_IDENTITIES", '{"local-secret":{"role":"admin"}}')
    request = Request({"type": "http", "headers": [(b"x-atlas-api-key", b"local-secret"), (b"x-atlas-role", b"reader")]})

    assert access_policy(request, "restricted") == "restricted"


def test_ingest_version_and_retrieve(tmp_path):
    store = AtlasStore(tmp_path / "atlas.sqlite3")
    first = ingest_bytes(
        store,
        "budget.txt",
        b"Budget is 100. Forecast is 120.",
        "finance",
        "atlas",
        "report",
        "public",
    )
    second = ingest_bytes(
        store,
        "contract.md",
        b"Renewal notice is required sixty days before renewal.",
        "legal",
        "atlas",
        "contract",
        "public",
    )
    assert first["chunks"] == 1 and second["chunks"] == 1
    rows = search("budget forecast", store.active_chunks(), "hybrid", 5)
    assert rows and rows[0].chunk.document_id == first["document_id"]


def test_access_filter(tmp_path):
    store = AtlasStore(tmp_path / "atlas.sqlite3")
    ingest_bytes(
        store,
        "restricted.txt",
        b"Restricted acquisition plan",
        "finance",
        "atlas",
        "report",
        "restricted",
    )
    assert store.active_chunks(access_policy="public") == []
    assert store.active_chunks(access_policy="restricted")


def test_secondary_document_views_respect_access_policy(tmp_path):
    from fastapi import HTTPException
    from starlette.requests import Request

    from atlas import api

    original_store = api.store
    try:
        api.store = AtlasStore(tmp_path / "atlas.sqlite3")
        ingest_bytes(api.store, "restricted.txt", b"Restricted acquisition plan", "finance", "atlas", "report", "restricted")
        document = api.store.list_documents()[0]
        request = Request({"type": "http", "headers": []})
        for endpoint in (api.document_versions, api.document_extraction):
            try:
                endpoint(document["document_id"], request)
            except HTTPException as exc:
                assert exc.status_code == 404
            else:
                raise AssertionError("restricted document leaked through secondary endpoint")
    finally:
        api.store = original_store
