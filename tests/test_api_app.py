import pytest
from fastapi.testclient import TestClient

from auto_doser.api.app import FRONTEND_DIST, app


def test_main_app_registers_calibration_routes() -> None:
    paths = app.openapi()["paths"]

    assert "/api/v1/calibration/start/{pump_id}" in paths
    assert "/api/v1/calibration/stop" in paths
    assert "/api/v1/calibration/complete" in paths


def test_frontend_distribution_path_targets_repository_frontend() -> None:
    assert FRONTEND_DIST.parts[-2:] == ("frontend", "dist")


def test_authentication_is_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AUTO_DOSER_PASSWORD", raising=False)

    assert TestClient(app).get("/api/v1/health").status_code == 200


def test_authentication_protects_frontend_and_api(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUTO_DOSER_PASSWORD", "test:password")
    client = TestClient(app)

    for path in ("/", "/api/v1/health", "/openapi.json"):
        response = client.get(path)
        assert response.status_code == 401
        assert response.headers["www-authenticate"].startswith("Basic ")

    assert client.post("/api/v1/emergency-stop").status_code == 401
    assert client.get("/api/v1/health", auth=("doser", "wrong")).status_code == 401
    assert client.get("/api/v1/health", headers={"Authorization": "Basic !!!"}).status_code == 401
    assert client.get("/api/v1/health", auth=("doser", "test:password")).json() == {"status": "ok"}


@pytest.mark.parametrize(
    "headers", [{"Origin": "http://other.test"}, {"Sec-Fetch-Site": "same-site"}]
)
def test_cross_origin_writes_are_rejected(
    monkeypatch: pytest.MonkeyPatch, headers: dict[str, str]
) -> None:
    monkeypatch.setenv("AUTO_DOSER_PASSWORD", "test-password")
    client = TestClient(app)
    client.auth = ("doser", "test-password")

    assert client.post("/api/v1/reset", headers=headers).status_code == 403
    assert client.post("/missing", headers={"Origin": "http://testserver"}).status_code == 404
    assert client.post("/missing").status_code == 404
