import sys
from pathlib import Path

import pytest

from provenyxis.dev_paths import (
    ensure_local_layout,
    local_path,
    local_root,
    project_root,
)


def test_canonical_local_layout_is_contained_and_ignored():
    paths = ensure_local_layout()
    assert project_root() == Path(__file__).resolve().parents[1]
    assert local_root() == project_root() / ".local"
    assert set(paths) == {"diagnostics", "models", "workspaces", "acceptance", "release-staging", "logs", "migration"}
    assert all(local_root() in path.parents for path in paths.values())


def test_local_path_rejects_traversal():
    with pytest.raises(ValueError):
        local_path("acceptance", "..", "outside")


def test_model_cache_cannot_escape_local_root(monkeypatch):
    monkeypatch.setenv("PROVENYXIS_MODEL_CACHE", str(project_root().parent / "outside-models"))
    with pytest.raises(RuntimeError):
        from provenyxis.dev_paths import model_cache_root
        model_cache_root()


def test_frozen_runtime_does_not_require_repository_root(monkeypatch):
    monkeypatch.delenv("PROVENYXIS_PROJECT_ROOT", raising=False)
    monkeypatch.delenv("PROVENYXIS_LOCAL_ROOT", raising=False)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert local_root() == (Path.home() / ".provenyxis" / ".local").resolve()
