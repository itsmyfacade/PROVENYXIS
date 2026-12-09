from atlas import api


def test_health():
    assert api.health()["status"] == "ok"
    paths = {route.path for route in api.app.routes}
    assert {
        "/health",
        "/readiness",
        "/v1/documents",
        "/v1/retrieve",
        "/v1/evidence/{chunk_id}",
        "/v1/jobs/{job_id}",
        "/ui",
    }.issubset(paths)
    assert {"/v1/finance/variance", "/v1/legal/compare", "/metrics"}.issubset(paths)
