"""Canonical, repository-local storage for development-only PROVENYXIS artifacts.

This module is intentionally separate from installed-application data paths.
The application continues to use explicit workspace and runtime environment
variables, while diagnostics, model caches, and acceptance evidence resolve
under the repository's ignored ``.local`` directory by default.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOCAL_ROOT = PROJECT_ROOT / ".local"

_KINDS = {
    "diagnostics": "diagnostics",
    "models": "models",
    "workspaces": "workspaces",
    "acceptance": "acceptance",
    "release-staging": "release-staging",
    "logs": "logs",
    "migration": "migration",
}


def project_root() -> Path:
    """Return the resolved PROVENYXIS repository root."""
    configured = os.getenv("PROVENYXIS_PROJECT_ROOT")
    root = Path(configured).expanduser().resolve() if configured else PROJECT_ROOT
    if not root.is_dir() or not (root / ".git").exists():
        raise RuntimeError(f"PROVENYXIS_PROJECT_ROOT is not a repository: {root}")
    return root


def local_root() -> Path:
    """Return the ignored development storage root beneath the repository."""
    configured_local = os.getenv("PROVENYXIS_LOCAL_ROOT")
    if configured_local:
        root = Path(configured_local).expanduser().resolve()
        if root.name != ".local":
            raise RuntimeError("PROVENYXIS_LOCAL_ROOT must name a .local directory")
        return root
    if getattr(sys, "frozen", False):
        # Frozen applications cannot discover a repository from the temporary
        # PyInstaller extraction directory. Keep runtime model metadata in the
        # normal per-user application area unless the launcher explicitly
        # supplies the canonical development .local root.
        return (Path.home() / ".provenyxis" / ".local").resolve()
    root = (project_root() / ".local").resolve()
    if root.parent != project_root():
        raise RuntimeError("PROVENYXIS local storage escaped the repository root")
    return root


def local_path(kind: str, *parts: str) -> Path:
    """Resolve a contained path in one of the canonical local storage areas."""
    try:
        directory = local_root() / _KINDS[kind]
    except KeyError as exc:
        raise ValueError(f"unknown PROVENYXIS local storage kind: {kind}") from exc
    candidate = (directory.joinpath(*parts)).resolve()
    if candidate != directory.resolve() and directory.resolve() not in candidate.parents:
        raise ValueError("PROVENYXIS local storage path escaped its assigned area")
    return candidate


def ensure_local_layout() -> dict[str, Path]:
    """Create the canonical ignored directories and return their paths."""
    paths = {kind: local_path(kind) for kind in _KINDS}
    for path in paths.values():
        path.mkdir(parents=True, exist_ok=True)
    return paths


def model_cache_root() -> Path:
    """Return the development model cache without falling back to a sibling root."""
    configured = os.getenv("PROVENYXIS_MODEL_CACHE")
    if configured:
        candidate = Path(configured).expanduser().resolve()
        if local_root() not in candidate.parents and candidate != local_root():
            raise RuntimeError("PROVENYXIS_MODEL_CACHE must be inside .local/models")
        return candidate
    return local_path("models", "hf-cache")
