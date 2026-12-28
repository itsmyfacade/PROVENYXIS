from __future__ import annotations

import json
import re
import sqlite3
import time
from collections.abc import Iterable
from contextlib import contextmanager
from pathlib import Path

from .models import EvidenceChunk, SourceReference

SCHEMA = """CREATE TABLE IF NOT EXISTS documents (document_id TEXT PRIMARY KEY, filename TEXT NOT NULL, department TEXT NOT NULL, project TEXT NOT NULL, document_type TEXT NOT NULL, active_version_id TEXT, access_policy TEXT NOT NULL); CREATE TABLE IF NOT EXISTS versions (version_id TEXT PRIMARY KEY, document_id TEXT NOT NULL, content_hash TEXT NOT NULL, created_at TEXT NOT NULL, status TEXT NOT NULL, metadata_json TEXT NOT NULL); CREATE TABLE IF NOT EXISTS chunks (chunk_id TEXT PRIMARY KEY, document_id TEXT NOT NULL, version_id TEXT NOT NULL, text TEXT NOT NULL, department TEXT NOT NULL, project TEXT NOT NULL, document_type TEXT NOT NULL, access_policy TEXT NOT NULL, source_json TEXT NOT NULL, content_hash TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1); CREATE TABLE IF NOT EXISTS jobs (job_id TEXT PRIMARY KEY, document_id TEXT NOT NULL, version_id TEXT NOT NULL, status TEXT NOT NULL, error TEXT, attempts INTEGER NOT NULL DEFAULT 0, available_at REAL NOT NULL DEFAULT 0, lease_until REAL, stage TEXT NOT NULL DEFAULT 'queued', submitted_at TEXT, started_at TEXT, completed_at TEXT, extraction_method TEXT, extraction_metadata_json TEXT); CREATE TABLE IF NOT EXISTS job_payloads (job_id TEXT PRIMARY KEY, filename TEXT NOT NULL, payload BLOB NOT NULL, metadata_json TEXT NOT NULL); CREATE TABLE IF NOT EXISTS source_files (document_id TEXT PRIMARY KEY, filename TEXT NOT NULL, content_hash TEXT NOT NULL, payload BLOB NOT NULL); CREATE TABLE IF NOT EXISTS projects (name TEXT PRIMARY KEY, department TEXT NOT NULL, access_policy TEXT NOT NULL, created_at TEXT NOT NULL); CREATE TABLE IF NOT EXISTS departments (department_id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL, access_policy TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);"""

DEFAULT_DEPARTMENTS = (
    "General", "Executive & Leadership", "Finance & Accounting", "Legal & Compliance",
    "Human Resources", "Operations", "Information Technology", "Engineering",
    "Research & Development", "Sales", "Marketing", "Customer Support",
    "Security & Risk", "Quality Assurance", "Procurement", "Administration",
)


def _department_id(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "general"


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
                "submitted_at": "ALTER TABLE jobs ADD COLUMN submitted_at TEXT",
                "started_at": "ALTER TABLE jobs ADD COLUMN started_at TEXT",
                "completed_at": "ALTER TABLE jobs ADD COLUMN completed_at TEXT",
                "extraction_method": "ALTER TABLE jobs ADD COLUMN extraction_method TEXT",
                "extraction_metadata_json": "ALTER TABLE jobs ADD COLUMN extraction_metadata_json TEXT",
            }
            for column, statement in migrations.items():
                if column not in columns:
                    db.execute(statement)
            db.execute(
                "INSERT OR IGNORE INTO projects (name, department, access_policy, created_at) "
                "SELECT project, department, access_policy, datetime('now') FROM documents "
                "WHERE project IS NOT NULL AND trim(project) <> ''"
            )
            for name in DEFAULT_DEPARTMENTS:
                db.execute("INSERT OR IGNORE INTO departments (department_id, name, access_policy, created_at) VALUES (?,?,?,datetime('now'))", (_department_id(name), name, "public"))
            db.execute("INSERT OR IGNORE INTO departments (department_id, name, access_policy, created_at) SELECT 'legacy-' || lower(replace(department, ' ', '-')), department, 'public', datetime('now') FROM documents WHERE trim(department) <> ''")
            db.commit()

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            yield db
        finally:
            db.close()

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
            db.execute("INSERT OR IGNORE INTO projects (name, department, access_policy, created_at) VALUES (?,?,?,datetime('now'))", (project, department, access_policy))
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
            db.execute("INSERT OR IGNORE INTO projects (name, department, access_policy, created_at) VALUES (?,?,?,datetime('now'))", (project, department, access_policy))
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

    def save_source(self, document_id, filename, content_hash, payload):
        with self.connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO source_files (document_id, filename, content_hash, payload) VALUES (?,?,?,?)",
                (document_id, filename, content_hash, payload),
            )
            db.commit()

    def get_source(self, document_id):
        with self.connect() as db:
            row = db.execute("SELECT document_id, filename, content_hash, payload FROM source_files WHERE document_id=?", (document_id,)).fetchone()
        return dict(row) if row else None

    def set_job(self, job_id, document_id, version_id, status, error=None):
        now = __import__("datetime").datetime.now(__import__("datetime").UTC).isoformat()
        with self.connect() as db:
            existing = db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
            db.execute(
                "INSERT OR REPLACE INTO jobs (job_id,document_id,version_id,status,error,attempts,available_at,lease_until,stage,submitted_at,started_at,completed_at,extraction_method,extraction_metadata_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (job_id, document_id, version_id, status, error, existing["attempts"] if existing else 0, 0, None, status, existing["submitted_at"] if existing else now, existing["started_at"] if existing else now, now if status in {"ready", "failed"} else None, existing["extraction_method"] if existing else None, existing["extraction_metadata_json"] if existing else None),
            )
            db.commit()

    def set_job_extraction(self, job_id, method, metadata):
        with self.connect() as db:
            db.execute("UPDATE jobs SET extraction_method=?, extraction_metadata_json=? WHERE job_id=?", (method, json.dumps(metadata or {}, sort_keys=True), job_id))
            db.commit()

    def queue_job(self, job_id, document_id, version_id, stage="queued"):
        now = __import__("datetime").datetime.now(__import__("datetime").UTC).isoformat()
        with self.connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO jobs (job_id,document_id,version_id,status,error,attempts,available_at,lease_until,stage,submitted_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                (job_id, document_id, version_id, "queued", None, 0, time.time(), None, stage, now),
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
                "UPDATE jobs SET status='processing', attempts=attempts+1, lease_until=?, error=NULL, started_at=COALESCE(started_at, datetime('now')) WHERE job_id=? AND status IN ('queued','retry')",
                (now + lease_seconds, row["job_id"]),
            ).rowcount
            db.commit()
        return row["job_id"] if updated else None

    def complete_job(self, job_id, stage="completed"):
        with self.connect() as db:
            db.execute(
                "UPDATE jobs SET status='completed', stage=?, lease_until=NULL, error=NULL, completed_at=datetime('now') WHERE job_id=?",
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
                "UPDATE jobs SET status=?, stage=?, error=?, available_at=?, lease_until=NULL, completed_at=CASE WHEN ?='failed' THEN datetime('now') ELSE completed_at END WHERE job_id=?",
                ("failed" if terminal else "retry", "failed", error, time.time() + retry_delay, "failed" if terminal else "retry", job_id),
            )
            db.commit()
        return not terminal

    def get_job(self, job_id):
        with self.connect() as db:
            row = db.execute("SELECT * FROM jobs WHERE job_id=?", (job_id,)).fetchone()
        return dict(row) if row else None

    def list_documents(self, access_policy="public"):
        with self.connect() as db:
            return [
                dict(row)
                for row in db.execute(
                    "SELECT * FROM documents WHERE access_policy=? OR access_policy='public' ORDER BY filename COLLATE NOCASE, document_id",
                    (access_policy,),
                ).fetchall()
            ]

    def list_projects(self, access_policy="public"):
        with self.connect() as db:
            rows = db.execute(
                "SELECT p.name, p.department, p.access_policy, p.created_at, COUNT(d.document_id) AS document_count "
                "FROM projects p LEFT JOIN documents d ON d.project=p.name AND (d.access_policy=? OR d.access_policy='public') "
                "WHERE p.access_policy=? OR p.access_policy='public' GROUP BY p.name, p.department, p.access_policy, p.created_at "
                "ORDER BY p.name COLLATE NOCASE",
                (access_policy, access_policy),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_departments(self, access_policy="public"):
        with self.connect() as db:
            rows = db.execute(
                "SELECT name AS department FROM departments WHERE archived=0 AND (access_policy=? OR access_policy='public') UNION SELECT DISTINCT department FROM documents WHERE access_policy=? OR access_policy='public' ORDER BY department COLLATE NOCASE",
                (access_policy, access_policy),
            ).fetchall()
        return [row["department"] for row in rows if row["department"]]

    def list_department_details(self, access_policy="public"):
        with self.connect() as db:
            rows = db.execute(
                "SELECT d.name, d.archived, COUNT(DISTINCT x.document_id) AS document_count "
                "FROM departments d LEFT JOIN documents x ON x.department=d.name "
                "WHERE (d.access_policy=? OR d.access_policy='public') AND d.archived=0 "
                "GROUP BY d.name, d.archived ORDER BY d.name COLLATE NOCASE",
                (access_policy,),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_department(self, name, access_policy="public"):
        name = str(name).strip()
        if not name:
            raise ValueError("department name is required")
        with self.connect() as db:
            try:
                db.execute("INSERT INTO departments (department_id, name, access_policy, created_at) VALUES (?,?,?,datetime('now'))", (_department_id(name), name, access_policy))
            except sqlite3.IntegrityError as exc:
                raise ValueError("department already exists") from exc
            db.commit()
        return name

    def rename_department(self, current_name, new_name, access_policy="public"):
        current_name, new_name = str(current_name).strip(), str(new_name).strip()
        if not current_name or not new_name:
            raise ValueError("current and new department names are required")
        with self.connect() as db:
            row = db.execute("SELECT name FROM departments WHERE name=? AND (access_policy=? OR access_policy='public')", (current_name, access_policy)).fetchone()
            if not row:
                raise ValueError("department not found")
            try:
                db.execute("UPDATE departments SET name=? WHERE name=?", (new_name, current_name))
                db.execute("UPDATE projects SET department=? WHERE department=?", (new_name, current_name))
                db.execute("UPDATE documents SET department=? WHERE department=?", (new_name, current_name))
                db.execute("UPDATE chunks SET department=? WHERE department=?", (new_name, current_name))
            except sqlite3.IntegrityError as exc:
                raise ValueError("department already exists") from exc
            db.commit()
        return new_name

    def archive_department(self, name, access_policy="public"):
        name = str(name).strip()
        with self.connect() as db:
            row = db.execute("SELECT name FROM departments WHERE name=? AND (access_policy=? OR access_policy='public')", (name, access_policy)).fetchone()
            if not row:
                raise ValueError("department not found")
            used = db.execute("SELECT 1 FROM documents WHERE department=? UNION SELECT 1 FROM projects WHERE department=? LIMIT 1", (name, name)).fetchone()
            if used:
                raise ValueError("department is still used by projects or documents")
            db.execute("UPDATE departments SET archived=1 WHERE name=?", (name,))
            db.commit()
        return name

    def reassign_department(self, source_name, target_name, access_policy="public"):
        source_name, target_name = str(source_name).strip(), str(target_name).strip()
        if not source_name or not target_name or source_name == target_name:
            raise ValueError("choose different source and destination departments")
        with self.connect() as db:
            allowed = db.execute(
                "SELECT name FROM departments WHERE name IN (?,?) AND archived=0 "
                "AND (access_policy=? OR access_policy='public')",
                (source_name, target_name, access_policy),
            ).fetchall()
            if len(allowed) != 2:
                raise ValueError("both departments must be active and authorized")
            count = db.execute("SELECT COUNT(*) FROM documents WHERE department=?", (source_name,)).fetchone()[0]
            db.execute("UPDATE documents SET department=? WHERE department=?", (target_name, source_name))
            db.execute("UPDATE chunks SET department=? WHERE department=?", (target_name, source_name))
            db.execute("UPDATE projects SET department=? WHERE department=?", (target_name, source_name))
            db.commit()
        return {"from": source_name, "to": target_name, "documents": count}

    def create_project(self, name, department, access_policy="public"):
        name = str(name).strip()
        department = str(department).strip()
        if not name or not department:
            raise ValueError("project name and department are required")
        with self.connect() as db:
            db.execute(
                "INSERT INTO projects (name, department, access_policy, created_at) VALUES (?,?,?,datetime('now'))",
                (name, department, access_policy),
            )
            db.commit()
        return next(project for project in self.list_projects(access_policy) if project["name"] == name)

    def rename_project(self, current_name, new_name, access_policy="public"):
        current_name = str(current_name).strip()
        new_name = str(new_name).strip()
        if not current_name or not new_name:
            raise ValueError("current and new project names are required")
        with self.connect() as db:
            row = db.execute("SELECT * FROM projects WHERE name=? AND (access_policy=? OR access_policy='public')", (current_name, access_policy)).fetchone()
            if not row:
                raise ValueError("project not found")
            db.execute("UPDATE projects SET name=? WHERE name=?", (new_name, current_name))
            db.execute("UPDATE documents SET project=? WHERE project=?", (new_name, current_name))
            db.execute("UPDATE chunks SET project=? WHERE project=?", (new_name, current_name))
            db.commit()
        return next(project for project in self.list_projects(access_policy) if project["name"] == new_name)

    def reclassify_document(self, document_id, project, department, access_policy="public"):
        project = str(project).strip()
        department = str(department).strip()
        with self.connect() as db:
            row = db.execute("SELECT * FROM documents WHERE document_id=? AND (access_policy=? OR access_policy='public')", (document_id, access_policy)).fetchone()
            if not row:
                raise ValueError("document not found")
            db.execute("UPDATE documents SET project=?, department=? WHERE document_id=?", (project, department, document_id))
            db.execute("UPDATE chunks SET project=?, department=? WHERE document_id=?", (project, department, document_id))
            db.execute("INSERT OR IGNORE INTO projects (name, department, access_policy, created_at) VALUES (?,?,?,datetime('now'))", (project, department, row["access_policy"]))
            db.commit()
        return self.get_document(document_id)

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
        document = self.get_document(document_id)
        active_id = document.get("active_version_id") if document else None
        return [
            {**dict(row), "active": row["version_id"] == active_id, "metadata": json.loads(row["metadata_json"] or "{}")}
            for row in rows
        ]

    def list_jobs(self, limit=100):
        with self.connect() as db:
            rows = db.execute(
                "SELECT jobs.*, documents.filename AS document_name, documents.document_type "
                "FROM jobs LEFT JOIN documents ON documents.document_id=jobs.document_id "
                "ORDER BY jobs.rowid DESC LIMIT ?", (limit,)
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
