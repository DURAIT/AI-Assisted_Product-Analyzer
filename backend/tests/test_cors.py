from tests.conftest import auth_header, signup


def _preflight(client, origin: str):
    return client.options(
        "/api/health",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )


def test_cors_allows_configured_web_and_capacitor_origins(client):
    for origin in (
        "http://localhost:5173",
        "https://localhost",
        "capacitor://localhost",
        "http://localhost",
    ):
        preflight = _preflight(client, origin)
        assert preflight.status_code in (200, 204), preflight.text
        assert preflight.headers.get("access-control-allow-origin") == origin

        health = client.get("/api/health", headers={"Origin": origin})
        assert health.status_code == 200
        assert health.headers.get("access-control-allow-origin") == origin


def test_cors_rejects_unknown_origin(client):
    origin = "https://evil.example"
    preflight = _preflight(client, origin)
    assert preflight.headers.get("access-control-allow-origin") != origin

    health = client.get("/api/health", headers={"Origin": origin})
    assert health.status_code == 200
    assert health.headers.get("access-control-allow-origin") != origin


def test_cors_allows_native_origin_on_authenticated_analyze(client):
    token, _ = signup(client)
    res = client.post(
        "/api/analyze",
        headers={**auth_header(token), "Origin": "https://localhost"},
        json={"query": "milk", "delivery_location": "Chennai", "skip_clarification": True},
    )
    assert res.status_code == 200, res.text
    assert res.headers.get("access-control-allow-origin") == "https://localhost"
