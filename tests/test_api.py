from provenyxis import api
from provenyxis.store import ProvenyxisStore


def test_health():
    assert api.health()["status"] == "ok"
    paths = {route.path for route in api.app.routes}
    assert {
        "/health",
        "/readiness",
        "/build-info",
        "/v1/updates/check",
        "/v1/documents",
        "/v1/overview",
        "/v1/retrieve",
        "/v1/evidence/{chunk_id}",
        "/v1/jobs/{job_id}",
        "/ui",
    }.issubset(paths)
    assert {"/v1/finance/variance", "/v1/finance/analyze", "/v1/legal/compare", "/v1/legal/analyze", "/metrics"}.issubset(paths)


def test_standard_api_excludes_route_home_integration():
    paths = {route.path for route in api.app.routes}
    assert not any("route-home" in path or "route_home" in path for path in paths)
    assert not hasattr(api, "validate_route_home_diagnostic_bundle")


def test_api_workspace_switching_handles_legacy_and_new_paths(monkeypatch, tmp_path):
    original_store = api.store
    try:
        monkeypatch.setenv("PROVENYXIS_WORKSPACE_REGISTRY", str(tmp_path / "workspaces.json"))
        api.store = ProvenyxisStore(tmp_path / "legacy.sqlite3")
        first = api.workspaces()["active"]
        second = api.create_workspace(api.WorkspaceRequest(name="Second"))
        for target in (second, first, second, first, first):
            result = api.activate_workspace(target["id"])
            assert result["workspace"]["id"] == target["id"]
    finally:
        api.store = original_store


def test_build_info_is_non_sensitive_release_identity(monkeypatch, tmp_path):
    monkeypatch.setenv("PROVENYXIS_VERSION", "0.1.0-test")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "abc123")
    monkeypatch.setenv("PROVENYXIS_BUILD_INFO_PATH", str(tmp_path / "missing-build-info.json"))
    info = api.build_info()
    assert info == {
        "product": "PROVENYXIS",
        "version": "0.1.0-test",
        "commit": "abc123",
        "build_id": "local",
        "build_timestamp": "unknown",
    }
    assert "PROVENYXIS_DB_PATH" not in info


def test_build_info_reads_packaged_identity_without_overriding_explicit_environment(monkeypatch, tmp_path):
    build_file = tmp_path / "build-info.json"
    build_file.write_text('{"product":"PROVENYXIS","version":"0.1.0-preview.16","commit":"release-sha","build_id":"tag"}', encoding="utf-8")
    monkeypatch.delenv("PROVENYXIS_VERSION", raising=False)
    monkeypatch.delenv("PROVENYXIS_COMMIT", raising=False)
    monkeypatch.delenv("RENDER_GIT_COMMIT", raising=False)
    monkeypatch.setenv("PROVENYXIS_BUILD_INFO_PATH", str(build_file))
    info = api.build_info()
    assert info["version"] == "0.1.0-preview.16"
    assert info["commit"] == "release-sha"
    assert info["build_id"] == "tag"


def test_build_info_explicit_runtime_identity_overrides_packaged_identity(monkeypatch, tmp_path):
    build_file = tmp_path / "build-info.json"
    build_file.write_text('{"version":"0.1.0-preview.16","commit":"packaged","build_id":"packaged"}', encoding="utf-8")
    monkeypatch.setenv("PROVENYXIS_BUILD_INFO_PATH", str(build_file))
    monkeypatch.setenv("PROVENYXIS_VERSION", "0.1.0-preview.17")
    monkeypatch.setenv("PROVENYXIS_COMMIT", "runtime-sha")
    monkeypatch.setenv("PROVENYXIS_BUILD_ID", "runtime-build")
    info = api.build_info()
    assert info["version"] == "0.1.0-preview.17"
    assert info["commit"] == "runtime-sha"
    assert info["build_id"] == "runtime-build"


def test_update_check_is_disabled_without_an_operator_feed(monkeypatch):
    monkeypatch.delenv("PROVENYXIS_UPDATE_MANIFEST_URL", raising=False)
    result = api.update_check()
    assert result["enabled"] is False
    assert result["status"] == "not_configured"
    assert result["available"] is False
    assert result["current_version"]


def test_update_check_uses_packaged_preview_version_and_channel(monkeypatch, tmp_path):
    build_file = tmp_path / "build-info.json"
    build_file.write_text('{"version":"0.1.0-preview.17"}', encoding="utf-8")
    monkeypatch.delenv("PROVENYXIS_UPDATE_MANIFEST_URL", raising=False)
    monkeypatch.delenv("PROVENYXIS_VERSION", raising=False)
    monkeypatch.setenv("PROVENYXIS_BUILD_INFO_PATH", str(build_file))
    result = api.update_check()
    assert result["current_version"] == "0.1.0-preview.17"
    assert result["channel"] == "preview"
