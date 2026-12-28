"""Stable, local workspace registry for the desktop workbench."""

from __future__ import annotations

import json
import re
import shutil
import uuid
from datetime import UTC, datetime
from pathlib import Path

_INVALID_NAME = re.compile(r"[<>:\"/\\|?*\x00-\x1f]")


class WorkspaceError(ValueError):
    """A user-correctable workspace lifecycle error."""


class WorkspaceRegistry:
    def __init__(self, registry_path: str | Path, legacy_path: str | Path):
        self.path = Path(registry_path).expanduser()
        self.legacy_path = Path(legacy_path).expanduser()

    def _read(self) -> dict:
        if not self.path.exists():
            return self._migrate_legacy()
        try:
            payload = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise WorkspaceError("workspace registry could not be read") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("workspaces"), list):
            raise WorkspaceError("workspace registry is invalid")
        payload = self._normalise(payload)
        return payload

    def _normalise(self, payload: dict) -> dict:
        workspaces = [item for item in payload["workspaces"] if isinstance(item, dict) and item.get("id") and item.get("path")]
        if not workspaces:
            raise WorkspaceError("workspace registry has no workspace")
        ids = {item["id"] for item in workspaces}
        primary_id = payload.get("primary_id") if payload.get("primary_id") in ids else workspaces[0]["id"]
        active_id = payload.get("active_id") if payload.get("active_id") in ids else primary_id
        changed = payload.get("workspaces") != workspaces or payload.get("primary_id") != primary_id or payload.get("active_id") != active_id
        payload["workspaces"] = workspaces
        payload["primary_id"] = primary_id
        payload["active_id"] = active_id
        if changed:
            self._write(payload)
        return payload

    def _write(self, payload: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        temporary.replace(self.path)

    def _migrate_legacy(self) -> dict:
        now = datetime.now(UTC).isoformat()
        payload = {
            "version": 1,
            "primary_id": "",
            "active_id": "",
            "workspaces": [],
        }
        if self.legacy_path.exists() or str(self.legacy_path):
            workspace = {
                "id": uuid.uuid4().hex,
                # New registries use the concise product default. Existing
                # registries are never renamed here, because the registry
                # cannot reliably distinguish a user-chosen legacy name.
                "name": "Primary",
                "path": str(self.legacy_path.resolve()),
                "created_at": now,
            }
            payload["workspaces"].append(workspace)
            payload["primary_id"] = workspace["id"]
            payload["active_id"] = workspace["id"]
        self._write(payload)
        return payload

    @staticmethod
    def _validate_name(name: str) -> str:
        value = str(name).strip()
        if not value:
            raise WorkspaceError("workspace name is required")
        if len(value) > 100:
            raise WorkspaceError("workspace name is too long")
        if _INVALID_NAME.search(value) or value in {".", ".."}:
            raise WorkspaceError("workspace name contains unsupported characters")
        return value

    def list(self) -> list[dict]:
        payload = self._read()
        return [
            {
                **workspace,
                "primary": workspace["id"] == payload.get("primary_id"),
                "active": workspace["id"] == payload.get("active_id"),
            }
            for workspace in payload["workspaces"]
        ]

    @staticmethod
    def database_path(workspace: dict) -> Path:
        """Resolve both legacy file paths and current managed workspace directories."""
        path = Path(workspace["path"]).expanduser().resolve()
        return path if path.suffix.lower() == ".sqlite3" else path / "provenyxis.sqlite3"

    def create(self, name: str, base_dir: str | Path | None = None) -> dict:
        value = self._validate_name(name)
        payload = self._read()
        if any(item["name"].casefold() == value.casefold() for item in payload["workspaces"]):
            raise WorkspaceError("a workspace with that name already exists")
        root = Path(base_dir or self.path.parent / "workspaces").expanduser().resolve()
        workspace_id = uuid.uuid4().hex
        path = (root / workspace_id).resolve()
        if root not in path.parents:
            raise WorkspaceError("workspace path is outside the managed root")
        path.mkdir(parents=True, exist_ok=False)
        workspace = {
            "id": workspace_id,
            "name": value,
            "path": str(path),
            "created_at": datetime.now(UTC).isoformat(),
        }
        payload["workspaces"].append(workspace)
        if not payload.get("primary_id"):
            payload["primary_id"] = workspace_id
        if not payload.get("active_id"):
            payload["active_id"] = workspace_id
        try:
            self._write(payload)
        except Exception:
            shutil.rmtree(path, ignore_errors=True)
            raise
        return next(item for item in self.list() if item["id"] == workspace_id)

    def _find(self, payload: dict, workspace_id: str) -> dict:
        for item in payload["workspaces"]:
            if item["id"] == workspace_id:
                return item
        raise WorkspaceError("workspace not found")

    def rename(self, workspace_id: str, name: str) -> dict:
        value = self._validate_name(name)
        payload = self._read()
        workspace = self._find(payload, workspace_id)
        if any(item["id"] != workspace_id and item["name"].casefold() == value.casefold() for item in payload["workspaces"]):
            raise WorkspaceError("a workspace with that name already exists")
        workspace["name"] = value
        self._write(payload)
        return next(item for item in self.list() if item["id"] == workspace_id)

    def activate(self, workspace_id: str) -> dict:
        payload = self._read()
        self._find(payload, workspace_id)
        payload["active_id"] = workspace_id
        self._write(payload)
        return next(item for item in self.list() if item["id"] == workspace_id)

    def set_primary(self, workspace_id: str) -> dict:
        payload = self._read()
        self._find(payload, workspace_id)
        payload["primary_id"] = workspace_id
        self._write(payload)
        return next(item for item in self.list() if item["id"] == workspace_id)

    def delete(self, workspace_id: str, confirmation: str) -> dict:
        payload = self._read()
        workspace = self._find(payload, workspace_id)
        if confirmation != workspace["name"]:
            raise WorkspaceError("type the workspace name to confirm permanent deletion")
        if workspace_id == payload.get("primary_id"):
            raise WorkspaceError("set another workspace as primary before deleting this workspace")
        if len(payload["workspaces"]) <= 1:
            raise WorkspaceError("the final workspace cannot be deleted")
        target = Path(workspace["path"]).resolve()
        managed_root = self.path.parent.resolve()
        if managed_root not in target.parents:
            raise WorkspaceError("workspace path is outside the managed workspace root")
        if workspace_id == payload.get("active_id"):
            replacement = next(item for item in payload["workspaces"] if item["id"] != workspace_id)
            payload["active_id"] = replacement["id"]
        payload["workspaces"] = [item for item in payload["workspaces"] if item["id"] != workspace_id]
        self._write(payload)
        if target.exists():
            shutil.rmtree(target)
        return {"deleted": workspace_id, "workspaces": self.list()}
