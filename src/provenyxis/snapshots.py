"""Validated, local project snapshots for the PROVENYXIS workbench."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import tempfile
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path

MAX_ARCHIVE_BYTES = 250 * 1024 * 1024
MAX_MEMBERS = 32
SNAPSHOT_SCHEMA = 1


def _safe_member(name: str) -> bool:
    path = Path(name)
    return bool(name) and not path.is_absolute() and ".." not in path.parts and name.replace("\\", "/") == "workspace.sqlite3"


def _manifest(store_path: Path, workspace_name: str) -> dict:
    return {
        "format": "provenyxis-project",
        "schema": SNAPSHOT_SCHEMA,
        "created_at": datetime.now(UTC).isoformat(),
        "workspace_name": workspace_name,
        "database_sha256": hashlib.sha256(store_path.read_bytes()).hexdigest(),
        "contains_source_bytes": True,
    }


def create_snapshot(store_path: str | Path, destination: str | Path, workspace_name: str) -> Path:
    source = Path(store_path).resolve()
    target = Path(destination).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise ValueError("the selected project file already exists")
    manifest = _manifest(source, workspace_name)
    temporary = target.with_suffix(target.suffix + ".tmp")
    with tempfile.TemporaryDirectory() as work:
        db_copy = Path(work) / "workspace.sqlite3"
        with sqlite3.connect(source) as source_db:
            destination_db = sqlite3.connect(db_copy)
            try:
                source_db.backup(destination_db)
            finally:
                destination_db.close()
        manifest["database_sha256"] = hashlib.sha256(db_copy.read_bytes()).hexdigest()
        with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(db_copy, "workspace.sqlite3")
            archive.writestr("manifest.json", json.dumps(manifest, indent=2, sort_keys=True))
    temporary.replace(target)
    return target


def create_recovery_checkpoint(store_path: str | Path, destination: str | Path, workspace_name: str) -> Path:
    """Atomically refresh an internal recovery checkpoint without overwriting user exports."""
    target = Path(destination).expanduser().resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.name}.{uuid.uuid4().hex}.tmp")
    create_snapshot(store_path, temporary, workspace_name)
    temporary.replace(target)
    return target


def validate_snapshot(payload: bytes) -> dict:
    if len(payload) > MAX_ARCHIVE_BYTES:
        raise ValueError("project file exceeds the supported size limit")
    with zipfile.ZipFile(__import__("io").BytesIO(payload)) as archive:
        members = archive.infolist()
        if len(members) > MAX_MEMBERS or any(not _safe_member(member.filename) and member.filename != "manifest.json" for member in members):
            raise ValueError("project file contains an unsafe or unsupported path")
        if {member.filename for member in members} != {"manifest.json", "workspace.sqlite3"}:
            raise ValueError("project file is incomplete")
        try:
            manifest = json.loads(archive.read("manifest.json"))
        except (ValueError, UnicodeDecodeError, KeyError) as exc:
            raise ValueError("project manifest is invalid") from exc
        if manifest.get("format") != "provenyxis-project" or manifest.get("schema") != SNAPSHOT_SCHEMA:
            raise ValueError("unsupported project file schema")
        database = archive.read("workspace.sqlite3")
        if hashlib.sha256(database).hexdigest() != manifest.get("database_sha256"):
            raise ValueError("project database integrity check failed")
        with tempfile.TemporaryDirectory() as work:
            database_path = Path(work) / "workspace.sqlite3"
            database_path.write_bytes(database)
            db = sqlite3.connect(database_path)
            try:
                tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            finally:
                db.close()
            if not {"documents", "versions", "chunks", "source_files"}.issubset(tables):
                raise ValueError("project database is not a PROVENYXIS workspace")
        return {"manifest": manifest, "database": database}
