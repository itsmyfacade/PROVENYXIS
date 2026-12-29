import json

import pytest

from provenyxis.workspaces import WorkspaceError, WorkspaceRegistry


def test_legacy_workspace_migration_is_stable(tmp_path):
    registry = WorkspaceRegistry(tmp_path / "registry.json", tmp_path / "legacy")
    first = registry.list()
    second = registry.list()
    assert len(first) == 1
    assert first == second
    assert first[0]["primary"] is True
    assert first[0]["active"] is True


def test_workspace_lifecycle_preserves_identity_and_requires_confirmation(tmp_path):
    registry = WorkspaceRegistry(tmp_path / "registry.json", tmp_path / "legacy")
    original = registry.list()[0]
    created = registry.create("Research")
    renamed = registry.rename(created["id"], "Research archive")
    assert renamed["id"] == created["id"]
    registry.activate(created["id"])
    with pytest.raises(WorkspaceError, match="type the workspace name"):
        registry.delete(created["id"], "wrong")
    result = registry.delete(created["id"], "Research archive")
    assert [item["id"] for item in result["workspaces"]] == [original["id"]]
    assert json.loads((tmp_path / "registry.json").read_text(encoding="utf-8"))["primary_id"] == original["id"]


def test_primary_workspace_cannot_be_deleted_until_replaced(tmp_path):
    registry = WorkspaceRegistry(tmp_path / "registry.json", tmp_path / "legacy")
    original = registry.list()[0]
    replacement = registry.create("Replacement")
    with pytest.raises(WorkspaceError, match="set another workspace as primary"):
        registry.delete(original["id"], original["name"])
    registry.set_primary(replacement["id"])
    result = registry.delete(original["id"], original["name"])
    assert [item["id"] for item in result["workspaces"]] == [replacement["id"]]


def test_workspace_names_reject_path_input(tmp_path):
    registry = WorkspaceRegistry(tmp_path / "registry.json", tmp_path / "legacy")
    for name in ("", "   ", "..", "bad/name", "bad\\name"):
        with pytest.raises(WorkspaceError):
            registry.create(name)


def test_repeated_switching_supports_legacy_file_and_new_directory(tmp_path):
    registry = WorkspaceRegistry(tmp_path / "registry.json", tmp_path / "legacy.sqlite3")
    first = registry.list()[0]
    second = registry.create("Second workspace")
    for target in (second, first, second, first, first):
        switched = registry.activate(target["id"])
        assert switched["id"] == target["id"]
        expected = "legacy.sqlite3" if target["id"] == first["id"] else "provenyxis.sqlite3"
        assert registry.database_path(switched).name == expected
