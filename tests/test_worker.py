import time

from provenyxis.store import ProvenyxisStore
from provenyxis.worker import recover_expired_jobs, run_once


def test_worker_claims_completes_and_records_attempt(tmp_path):
    store = ProvenyxisStore(tmp_path / "provenyxis.sqlite3")
    store.queue_job("job-1", "doc-1", "doc-1-v1")

    result = run_once(store, lambda job: None)

    assert result["status"] == "completed"
    assert result["attempts"] == 1


def test_worker_retries_then_fails_after_bound(tmp_path):
    store = ProvenyxisStore(tmp_path / "provenyxis.sqlite3")
    store.queue_job("job-1", "doc-1", "doc-1-v1")

    first = run_once(store, lambda job: (_ for _ in ()).throw(RuntimeError("bad")), max_attempts=2)
    assert first["status"] == "retry"
    with store.connect() as db:
        db.execute("UPDATE jobs SET available_at=?", (time.time() - 1,))
        db.commit()
    second = run_once(store, lambda job: (_ for _ in ()).throw(RuntimeError("bad")), max_attempts=2)
    assert second["status"] == "failed"
    assert second["attempts"] == 2


def test_worker_recovers_expired_lease(tmp_path):
    store = ProvenyxisStore(tmp_path / "provenyxis.sqlite3")
    store.queue_job("job-1", "doc-1", "doc-1-v1")
    assert store.claim_job(lease_seconds=-1) == "job-1"

    assert recover_expired_jobs(store) == 1
    assert store.get_job("job-1")["status"] == "retry"
