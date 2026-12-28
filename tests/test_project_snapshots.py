import io
import zipfile

import pytest

from provenyxis.ingest import ingest_bytes
from provenyxis.snapshots import (
    create_recovery_checkpoint,
    create_snapshot,
    validate_snapshot,
)
from provenyxis.store import ProvenyxisStore


def test_snapshot_round_trip_preserves_source_and_evidence(tmp_path):
    store = ProvenyxisStore(tmp_path / "workspace.sqlite3")
    created = ingest_bytes(store, "source.txt", b"Evidence preserved", "General", "Workspace sources")
    snapshot = create_snapshot(store.path, tmp_path / "project.pvp", "Primary")

    payload = validate_snapshot(snapshot.read_bytes())
    assert payload["manifest"]["contains_source_bytes"] is True
    restored = ProvenyxisStore(tmp_path / "restored.sqlite3")
    restored.path.write_bytes(payload["database"])
    restored = ProvenyxisStore(restored.path)
    assert restored.get_document(created["document_id"])["filename"] == "source.txt"
    assert restored.get_source(created["document_id"])["payload"] == b"Evidence preserved"


def test_snapshot_rejects_tampered_database(tmp_path):
    store = ProvenyxisStore(tmp_path / "workspace.sqlite3")
    snapshot = create_snapshot(store.path, tmp_path / "project.pvp", "Primary")
    with zipfile.ZipFile(snapshot) as archive:
        manifest = archive.read("manifest.json")
        database = bytearray(archive.read("workspace.sqlite3"))
    database[-1] ^= 1
    tampered = io.BytesIO()
    with zipfile.ZipFile(tampered, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", manifest)
        archive.writestr("workspace.sqlite3", database)
    with pytest.raises(ValueError, match="integrity"):
        validate_snapshot(tampered.getvalue())


def test_recovery_checkpoint_refreshes_after_interrupted_work(tmp_path):
    store = ProvenyxisStore(tmp_path / "workspace.sqlite3")
    destination = tmp_path / "recovery" / "autosave-latest.pvp"
    create_recovery_checkpoint(store.path, destination, "Primary")
    first = destination.read_bytes()
    store.create_department("Research")
    create_recovery_checkpoint(store.path, destination, "Primary")
    second = destination.read_bytes()
    assert second != first
    assert validate_snapshot(second)["manifest"]["workspace_name"] == "Primary"


def test_snapshot_rejects_traversal_member(tmp_path):
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        archive.writestr("manifest.json", "{}")
        archive.writestr("../workspace.sqlite3", b"bad")
    with pytest.raises(ValueError, match="unsafe"):
        validate_snapshot(payload.getvalue())
