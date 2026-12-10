from provenyxis.ingest import enqueue_bytes, ingest_bytes
from provenyxis.store import ProvenyxisStore
from provenyxis.worker import run_ingest_once


def test_async_upload_becomes_searchable_without_manual_database_work(tmp_path):
    store = ProvenyxisStore(tmp_path / "provenyxis.sqlite3")
    queued = enqueue_bytes(store, "queued.txt", b"Budget variance is 12 percent")
    assert store.get_job(queued["job_id"])["status"] == "queued"

    result = run_ingest_once(store)

    assert result["job"]["status"] == "ready"
    assert result["result"]["chunks"] == 1
    assert store.active_chunks()
    assert store.get_payload(queued["job_id"]) is None


def test_failed_reprocessing_preserves_previous_active_version(tmp_path, monkeypatch):
    store = ProvenyxisStore(tmp_path / "provenyxis.sqlite3")
    first = ingest_bytes(store, "report.txt", b"Original approved evidence", document_id="doc-stable")
    queued = enqueue_bytes(store, "report.txt", b"Replacement evidence", document_id="doc-stable")

    def fail_extract(*_args, **_kwargs):
        raise ValueError("simulated extraction failure")

    monkeypatch.setattr("provenyxis.ingest.extract_bytes", fail_extract)
    result = run_ingest_once(store)

    assert result["job"]["status"] == "retry"
    assert store.get_job(queued["job_id"])["version_id"] != first["version_id"]
    active = store.active_chunks()
    assert len(active) == 1
    assert active[0].version_id == first["version_id"]
