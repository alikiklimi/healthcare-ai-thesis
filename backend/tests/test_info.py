from app.core.config import settings_from_request
from app.main import create_app


def test_info_returns_metadata_and_modules(client):
    response = client.get("/api/v1/info")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Αλικάντζαρος API"
    assert body["environment"] == "test"
    assert "Not for diagnosis" in body["disclaimer"]
    ids = [m["id"] for m in body["modules"]]
    assert {"diabetes", "dermatology", "analytics"} <= set(ids)
    assert all(m["status"] in {"planned", "in_progress", "available", "deferred"} for m in body["modules"])


def test_info_uses_dependency_override(client):
    from app.core.config import Settings

    app = client.app
    app.dependency_overrides[settings_from_request] = lambda: Settings(_env_file=None, environment="production")
    try:
        assert client.get("/api/v1/info").json()["environment"] == "production"
    finally:
        app.dependency_overrides.clear()


def test_cors_allows_configured_origin(client):
    response = client.options(
        "/api/v1/info",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_rejects_unknown_origin(client):
    response = client.get("/api/v1/info", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_unknown_route_returns_404(client):
    assert client.get("/api/v1/does-not-exist").status_code == 404


def test_create_app_defaults_to_env_settings():
    assert create_app().title


def test_module_statuses_match_the_delivered_work(client):
    """The home page shows these statuses; they must say what the app really offers."""
    modules = {m["id"]: m for m in client.get("/api/v1/info").json()["modules"]}
    assert {k: m["status"] for k, m in modules.items()} == {
        "diabetes": "available",
        "dermatology": "available",
        "analytics": "available",
        "explainability": "available",
        "covid": "deferred",  # decision #36: deferred, scope change pending the supervisor
        "forecasting": "available",
    }
    assert "Grad-CAM" in modules["explainability"]["description"]
    assert "dissertation only" in modules["explainability"]["description"]
