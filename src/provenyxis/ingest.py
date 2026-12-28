from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime

from .chunk import chunk_text
from .extract import extract_bytes
from .store import ProvenyxisStore


def _process_payload(store, job_id, document_id, version_id, filename, payload, metadata):
    store.set_job_stage(job_id, "extracting")
    content_hash = hashlib.sha256(payload).hexdigest()
    text, method, extraction_metadata = extract_bytes(filename, payload)
    store.set_job_stage(job_id, "staging")
    store.stage_document(
        document_id,
        filename,
        metadata["department"],
        metadata["project"],
        metadata["document_type"],
        metadata["access_policy"],
        version_id,
        content_hash,
        {"created_at": datetime.now(UTC).isoformat(), "metadata": extraction_metadata},
    )
    chunks = chunk_text(
        text,
        document_id,
        version_id,
        filename,
        metadata["department"],
        metadata["project"],
        metadata["document_type"],
        metadata["access_policy"],
        method,
    )
    store.set_job_stage(job_id, "indexing")
    store.add_chunks(chunks, active=0)
    store.set_job_stage(job_id, "activating")
    store.activate_version(document_id, version_id)
    store.set_job_stage(job_id, "indexed")
    store.set_job_extraction(job_id, method, extraction_metadata)
    return content_hash, method, extraction_metadata, len(chunks)


def ingest_bytes(
    store: ProvenyxisStore,
    filename: str,
    payload: bytes,
    department="finance",
    project="demo",
    document_type="report",
    access_policy="public",
    document_id=None,
):
    content_hash = hashlib.sha256(payload).hexdigest()
    document_id = document_id or f"doc-{content_hash[:16]}"
    version_id = f"{document_id}-v{content_hash[:12]}"
    job_id = str(uuid.uuid4())
    store.set_job(job_id, document_id, version_id, "processing")
    try:
        content_hash, method, _metadata, chunk_count = _process_payload(
            store, job_id, document_id, version_id, filename, payload,
            {"department": department, "project": project, "document_type": document_type, "access_policy": access_policy},
        )
        store.save_source(document_id, filename, content_hash, payload)
        store.set_job(job_id, document_id, version_id, "ready")
        return {
            "job_id": job_id,
            "document_id": document_id,
            "version_id": version_id,
            "content_hash": content_hash,
            "chunks": chunk_count,
            "extraction_method": method,
        }
    except Exception as exc:
        store.set_job(job_id, document_id, version_id, "failed", str(exc))
        raise


def enqueue_bytes(store, filename, payload, department="finance", project="demo", document_type="report", access_policy="public", document_id=None):
    content_hash = hashlib.sha256(payload).hexdigest()
    document_id = document_id or f"doc-{content_hash[:16]}"
    version_id = f"{document_id}-v{content_hash[:12]}"
    job_id = str(uuid.uuid4())
    metadata = {"department": department, "project": project, "document_type": document_type, "access_policy": access_policy}
    store.queue_job(job_id, document_id, version_id)
    store.queue_payload(job_id, filename, payload, metadata)
    return {"job_id": job_id, "document_id": document_id, "version_id": version_id, "content_hash": content_hash, "status": "queued"}


def process_queued_job(store, job_id):
    job = store.get_job(job_id)
    payload = store.get_payload(job_id)
    if not job or not payload:
        raise ValueError(f"queued payload not found for {job_id}")
    metadata = json.loads(payload["metadata_json"])
    content_hash, method, extraction_metadata, chunk_count = _process_payload(
        store, job_id, job["document_id"], job["version_id"], payload["filename"], payload["payload"], metadata
    )
    store.set_job(job_id, job["document_id"], job["version_id"], "ready")
    store.delete_payload(job_id)
    return {"job_id": job_id, "content_hash": content_hash, "extraction_method": method, "metadata": extraction_metadata, "chunks": chunk_count}
