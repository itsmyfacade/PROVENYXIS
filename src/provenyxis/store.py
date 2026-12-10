from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Iterable
from pathlib import Path

from .models import EvidenceChunk, SourceReference

SCHEMA = """CREATE TABLE IF NOT EXISTS documents (document_id TEXT PRIMARY KEY, filename TEXT NOT NULL, department TEXT NOT NULL, project TEXT NOT NULL, document_type TEXT NOT NULL, active_version_id TEXT, access_policy TEXT NOT NULL); CREATE TABLE IF NOT EXISTS versions (version_id TEXT PRIMARY KEY, document_id TEXT NOT NULL, content_hash TEXT NOT NULL, created_at TEXT NOT NULL, status TEXT NOT NULL, metadata_json TEXT NOT NULL); CREATE TABLE IF NOT EXISTS chunks (chunk_id TEXT PRIMARY KEY, document_id TEXT NOT NULL, version_id TEXT NOT NULL, text TEXT NOT NULL, department TEXT NOT NULL, project TEXT NOT NULL, document_type TEXT NOT NULL, access_policy TEXT NOT NULL, source_json TEXT NOT NULL, content_hash TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1); CREATE TABLE IF NOT EXISTS jobs (job_id TEXT PRIMARY KEY, document_id TEXT NOT NULL, version_id TEXT NOT NULL, status TEXT NOT NULL, error TEXT, attempts INTEGER NOT NULL DEFAULT 0, available_at REAL NOT NULL DEFAULT 0, lease_until REAL, stage TEXT NOT NULL DEFAULT 'queued'); CREATE TABLE IF NOT EXISTS job_payloads (job_id TEXT PRIMARY KEY, filename TEXT NOT NULL, payload BLOB NOT NULL, metadata_json TEXT NOT NULL);"""


class ProvenyxisStore:
    def __init__(self, path: str | Path = "data/runtime/provenyxis.sqlite3"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript(SCHEMA)
            columns = {row[1] for row in db.execute("PRAGMA table_info(jobs)")}
            migrations = {
                "attempts": "ALTER TABLE jobs ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0",
                "available_at": "ALTER TABLE jobs ADD COLUMN available_at REAL NOT NULL DEFAULT 0",
                "lease_until": "ALTER TABLE jobs ADD COLUMN lease_until REAL",
                "stage": "ALTER TABLE jobs ADD COLUMN stage TEXT NOT NULL DEFAULT 'queued'",
            }
            for column, statement in migrations.items():
                if column not in columns:
                    db.execute(statement)

    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def upsert_document(
        self,
        document_id,
        filename,
        department,
        project,
        document_type,
        access_policy,
        version_id,
        content_hash,
        metadata,
    ):
        with self.connect() as db:
            db.execute(
                "INSERT INTO documents VALUES (?,?,?,?,?,?,?) ON CONFLICT(document_id) DO UPDATE SET filename=excluded.filename, department=excluded.department, project=excluded.project, document_type=excluded.document_type, active_version_id=excluded.active_version_id, access_policy=excluded.access_policy",
                (
                    document_id,
                    filename,
                    department,
                    project,
                    document_type,
                    version_id,
                    access_policy,
                ),
            )
            db.execute(
                "INSERT INTO versions VALUES (?,?,?,?,?,?) ON CONFLICT(version_id) DO UPDATE SET content_hash=excluded.content_hash, created_at=excluded.created_at, status=excluded.status, metadata_json=excluded.metadata_json",
                (
                    version_id,
                    document_id,
                    content_hash,
                    metadata["created_at"],
                    "ready",
                    json.dumps(metadata, sort_keys=True),
                ),
            )
            db.execute("UPDATE chunks SET active=0 WHERE document_id=?", (document_id,))
            db.commit()

    def stage_document(
        self,
        document_id,
        filename,
        department,
        project,
        document_type,
        access_policy,
        version_id,
        content_hash,
        metadata,
    ):
        """Persist a processing version without changing active evidence."""
        with self.connect() as db:
            existing = db.execute(
                "SELECT active_version_id FROM documents WHERE document_id=?",
                (document_id,),
            ).fetchone()
            active_version = existing["active_version_id"] if existing else None
            db.execute(
                "INSERT INTO documents VALUES (?,?,?,?,?,?,?) ON CONFLICT(document_id) DO UPDATE SET filename=excluded.filename, department=excluded.department, project=excluded.project, document_type=excluded.document_type, access_policy=excluded.access_policy",
                (
                    document_id,
                    filename,
                    department,
                    project,
                    document_type,
                    active_version,
                    access_policy,
                ),
            )
            db.execute(
                "INSERT INTO versions VALUES (?,?,?,?,?,?) ON CONFLICT(version_id) DO UPDATE SET content_hash=excluded.content_hash, created_at=excluded.created_at, status=excluded.status, metadata_json=excluded.metadata_json",
                (
                    version_id,
                    document_id,
                    content_hash,
                    metadata["created_at"],
                    "processing",
                    json.dumps(metadata, sort_keys=True),
                ),
            )
            db.commit()

    def activate_version(self, document_id, version_id):
        """Atomically make a fully indexed version the active evidence set."""
        with self.connect() as db:
            db.execute("UPDATE chunks SET active=0 WHERE document_id=?", (document_id,))
            db.execute(
                "UPDATE chunks SET active=1 WHERE document_id=? AND version_id=?",
                (document_id, version_id),
            )
            db.execute(
                "UPDATE versions SET status=CASE WHEN version_id=? THEN 'ready' ELSE status END WHERE document_id=?",
                (version_id, document_id),
            )
            db.execute(
                "UPDATE documents SET active_version_id=? WHERE document_id=?",
                (version_id, document_id),
            )
            db.commit()

    def add_chunks(self, chunks: Iterable[EvidenceChunk], active=1):
        with self.connect() as db:
            for c in chunks:
                db.execute(
                    "INSERT OR REPLACE INTO chunks VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        c.chunk_id,
                        c.document_id,
                        c.version_id,
                        c.text,
                        c.department,
                        c.project,
                        c.document_type,
                        c.access_policy,
                        json.dumps(c.source.__dict__, sort_keys=True),
                        c.content_hash,
                        active,
                    ),
                )
            db.commit()

    def set_job(self, job_id, document_id, version_id, status, error=None):
        with self.connect() as db:
            existing = db.execute("SELECT attempts FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            db.execute(
                "INSERT OR REPLACE INTO jobs (job_id,document_id,version_id,status,error,attempts,available_at,lease_until,stage) VALUES (?,?,?,?,?,?,?,?,?)",
                (job_id, document_id, version_id, status, error, existing["attempts"] if existing else 0, 0, None, status),
            )
            db.commit()

    def queue_job(self, job_id, document_id, version_id, stage="queued"):
        with self.connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO jobs (job_id,document_id,version_id,status,error,attempts,available_at,lease_until,stage) VALUES (?,?,?,?,?,?,?,?,?)",
                (job_id, document_id, version_id, "queued", None, 0, time.time(), None, stage),
            )
            db.commit()

    def queue_payload(self, job_id, filename, payload, metadata):
        with self.connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO job_payloads (job_id,filename,payload,metadata_json) VALUES (?,?,?,?)",
                (job_id, filename, payload, json.dumps(metadata, sort_keys=True)),
            )
            db.commit()

    def get_payload(self, job_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM job_payloads WHERE job_id=?", (job_id,)).fetchone()
        return dict(row) if row else None

    def delete_payload(self, job_id):
        with self.connect() as db:
            db.execute("DELETE FROM job_payloads WHERE job_id=?", (job_id,))
            db.commit()

    def set_job_stage(self, job_id, stage):
        with self.connect() as db:
            db.execute("UPDATE jobs SET stage=? WHERE job_id=?", (stage, job_id))
            db.commit()

    def claim_job(self, lease_seconds=300):
        now = time.time()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT job_id FROM jobs WHERE status IN ('queued','retry') AND available_at<=? ORDER BY rowid LIMIT 1",
                (now,),
            ).fetchone()
            if not row:
                db.commit()
                return None
            updated = db.execute(
                "UPDATE jobs SET status='processing', attempts=attempts+1, lease_until=?, error=NULL WHERE job_id=? AND status IN ('queued','retry')",
                (now + lease_seconds, row["job_id"]),
            ).rowcount
            db.commit()
        return row["job_id"] if updated else None

    def complete_job(self, job_id, stage="completed"):
        with self.connect() as db:
            db.execute(
                "UPDATE jobs SET status='completed', stage=?, lease_until=NULL, error=NULL WHERE job_id=?",
                (stage, job_id),
            )
            db.commit()

    def fail_job(self, job_id, error, retry_delay=0, max_attempts=3):
        with self.connect() as db:
            row = db.execute("SELECT attempts FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            if not row:
                return False
            terminal = row["attempts"] >= max_attempts
            db.execute(
                "UPDATE jobs SET status=?, stage=?, error=?, available_at=?, lease_until=NULL WHERE job_id=?",
                ("failed" if terminal else "retry", "failed", error, time.time() + retry_delay, job_id),
            )
            db.commit()
        return not terminal

    def get_job(self, job_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        return dict(row) if row else None

    def list_documents(self):
        with self.connect() as db:
            return [
                dict(row)
                for row in db.execute(
                    "SELECT * FROM documents ORDER BY document_id"
                ).fetchall()
            ]

    def get_document(self, document_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM documents WHERE document_id=?", (document_id,)).fetchone()
        return dict(row) if row else None

    def list_versions(self, document_id):
        with self.connect() as db:
            rows = db.execute(
                "SELECT * FROM versions WHERE document_id=? ORDER BY created_at DESC",
                (document_id,),
            ).fetchall()
        return [
            {**dict(row), "metadata": json.loads(row["metadata_json"] or "{}")}
            for row in rows
        ]

    def list_jobs(self, limit=100):
        with self.connect() as db:
            rows = db.execute(
                "SELECT * FROM jobs ORDER BY rowid DESC LIMIT ?", (limit,)
            ).fetchall()
        return [dict(row) for row in rows]

    def document_chunks(self, document_id, access_policy="public"):
        with self.connect() as db:
            rows = db.execute(
                "SELECT * FROM chunks WHERE document_id=? AND active=1 AND (access_policy=? OR access_policy='public') ORDER BY rowid",
                (document_id, access_policy),
            ).fetchall()
        return [
            {
                "chunk_id": row["chunk_id"],
                "document_id": row["document_id"],
                "version_id": row["version_id"],
                "text": row["text"],
                "source": json.loads(row["source_json"] or "{}"),
                "content_hash": row["content_hash"],
            }
            for row in rows
        ]

    def version_chunks(self, document_id, version_id, access_policy="public"):
        """Return chunks for a specific version, including inactive history."""
        with self.connect() as db:
            rows = db.execute(
                "SELECT * FROM chunks WHERE document_id=? AND version_id=? AND (access_policy=? OR access_policy='public') ORDER BY rowid",
                (document_id, version_id, access_policy),
            ).fetchall()
        return [
            {
                "chunk_id": row["chunk_id"],
                "document_id": row["document_id"],
                "version_id": row["version_id"],
                "text": row["text"],
                "source": json.loads(row["source_json"] or "{}"),
                "content_hash": row["content_hash"],
                "active": bool(row["active"]),
            }
            for row in rows
        ]

    def get_chunk(self, chunk_id, access_policy="public"):
        with self.connect() as db:
            row = db.execute(
                "SELECT * FROM chunks WHERE chunk_id=? AND active=1 AND (access_policy=? OR access_policy='public')",
                (chunk_id, access_policy),
            ).fetchone()
        if not row:
            return None
        return EvidenceChunk(
            row["chunk_id"],
            row["document_id"],
            row["version_id"],
            row["text"],
            row["department"],
            row["project"],
            row["document_type"],
            row["access_policy"],
            SourceReference(**json.loads(row["source_json"])),
            row["content_hash"],
        )

    def active_chunks(self, department=None, project=None, access_policy="public"):
        sql = "SELECT * FROM chunks WHERE active=1 AND (access_policy=? OR access_policy='public')"
        args = [access_policy]
        if department:
            sql += " AND department=?"
            args.append(department)
        if project:
            sql += " AND project=?"
            args.append(project)
        with self.connect() as db:
            rows = db.execute(sql, args).fetchall()
        result = []
        for r in rows:
            result.append(
                EvidenceChunk(
                    r["chunk_id"],
                    r["document_id"],
                    r["version_id"],
                    r["text"],
                    r["department"],
                    r["project"],
                    r["document_type"],
                    r["access_policy"],
                    SourceReference(**json.loads(r["source_json"])),
                    r["content_hash"],
                )
            )
        return result
