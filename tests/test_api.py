from atlas import api


def test_health():
    assert api.health()["status"] == "ok"
    paths = {route.path for route in api.app.routes}
    assert {
        "/health",
        "/readiness",
        "/build-info",
        "/v1/documents",
        "/v1/overview",
        "/v1/retrieve",
        "/v1/evidence/{chunk_id}",
        "/v1/jobs/{job_id}",
        "/ui",
    }.issubset(paths)
    assert {"/v1/finance/variance", "/v1/finance/analyze", "/v1/legal/compare", "/v1/legal/analyze", "/metrics"}.issubset(paths)


def test_build_info_is_non_sensitive_release_identity(monkeypatch):
    monkeypatch.setenv("PROVENYXIS_VERSION", "0.1.0-test")
    monkeypatch.setenv("RENDER_GIT_COMMIT", "abc123")
    info = api.build_info()
    assert info == {
        "product": "PROVENYXIS",
        "version": "0.1.0-test",
        "commit": "abc123",
        "build_id": "local",
        "build_timestamp": "unknown",
    }
    assert "ATLAS_DB_PATH" not in info
