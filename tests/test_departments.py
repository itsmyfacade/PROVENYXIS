import pytest

from provenyxis.ingest import ingest_bytes
from provenyxis.store import ProvenyxisStore


def test_departments_are_seeded_and_persisted(tmp_path):
    store = ProvenyxisStore(tmp_path / "departments.sqlite3")
    assert "Finance & Accounting" in store.list_departments()
    store.create_department("Product Research")
    assert "Product Research" in store.list_departments()


def test_department_rename_preserves_document_identity(tmp_path):
    store = ProvenyxisStore(tmp_path / "rename.sqlite3")
    created = ingest_bytes(store, "source.txt", b"content", "General", "work", "report", "public")
    renamed = store.rename_department("General", "Research")
    assert renamed == "Research"
    assert store.get_document(created["document_id"])["department"] == "Research"
    assert "Research" in store.list_departments()


def test_department_archive_rejects_used_department(tmp_path):
    store = ProvenyxisStore(tmp_path / "archive.sqlite3")
    ingest_bytes(store, "source.txt", b"content", "General", "work", "report", "public")
    with pytest.raises(ValueError, match="still used"):
        store.archive_department("General")


def test_unused_department_can_be_archived(tmp_path):
    store = ProvenyxisStore(tmp_path / "archive-unused.sqlite3")
    store.create_department("Temporary Research")
    assert store.archive_department("Temporary Research") == "Temporary Research"
    assert "Temporary Research" not in store.list_departments()


def test_occupied_department_can_be_reassigned_atomically(tmp_path):
    store = ProvenyxisStore(tmp_path / "reassign.sqlite3")
    store.create_department("Source Research")
    store.create_department("Reviewed Research")
    store.upsert_document(
        "doc-reassign", "source.txt", "Source Research", "Workspace sources", "report", "public", "v1", "hash", {"method": "native", "created_at": "2026-12-27T00:00:00+00:00"}
    )
    result = store.reassign_department("Source Research", "Reviewed Research")
    assert result["documents"] == 1
    assert store.get_document("doc-reassign")["department"] == "Reviewed Research"
    assert store.archive_department("Source Research") == "Source Research"
