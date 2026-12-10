from __future__ import annotations

import time

from .ingest import process_queued_job
from .store import ProvenyxisStore


def claim_job(store: ProvenyxisStore, lease_seconds: int = 300):
    """Atomically claim one queued job for a short-lived local worker lease."""
    return store.claim_job(lease_seconds)


def recover_expired_jobs(store: ProvenyxisStore):
    with store.connect() as db:
        rows = db.execute(
            "SELECT job_id FROM jobs WHERE status='processing' AND lease_until<?",
            (time.time(),),
        ).fetchall()
        for row in rows:
            db.execute(
                "UPDATE jobs SET status='retry', stage='recovered', error=?, available_at=?, lease_until=NULL WHERE job_id=? AND status='processing'",
                ("worker lease expired", time.time(), row["job_id"]),
            )
        db.commit()
    return len(rows)


def run_once(store: ProvenyxisStore, handler, lease_seconds=300, max_attempts=3):
    """Run one durable job through a caller-supplied processing handler."""
    job_id = store.claim_job(lease_seconds)
    if not job_id:
        return None
    try:
        handler(store.get_job(job_id))
        store.complete_job(job_id)
    except Exception as exc:  # noqa: BLE001 - persist worker failure diagnostics
        job = store.get_job(job_id)
        store.fail_job(
            job_id,
            str(exc),
            retry_delay=2 ** max(0, job["attempts"] - 1),
            max_attempts=max_attempts,
        )
    return store.get_job(job_id)


def run_ingest_once(store: ProvenyxisStore, lease_seconds=300, max_attempts=3):
    """Claim and process one persisted document payload."""
    job_id = store.claim_job(lease_seconds)
    if not job_id:
        return None
    try:
        result = process_queued_job(store, job_id)
        return {"job": store.get_job(job_id), "result": result}
    except Exception as exc:  # noqa: BLE001 - persist failure before worker continues
        job = store.get_job(job_id)
        store.fail_job(job_id, str(exc), retry_delay=2 ** max(0, job["attempts"] - 1), max_attempts=max_attempts)
        return {"job": store.get_job(job_id), "result": None}
