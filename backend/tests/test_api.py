from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_score_endpoint():
    response = client.post(
        "/api/score",
        json={"kind": "certification", "subscores": {"recognition": 1.0, "value": 1.0}},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["score"] == 50
    assert body["accessible"] is True


def test_score_endpoint_not_accessible():
    response = client.post(
        "/api/score",
        json={
            "kind": "opportunity",
            "subscores": {"accessibility": 1.0},
            "eliminatory_failures": ["Pays de résidence refusé"],
        },
    )
    assert response.json()["score"] == 0
    assert response.json()["accessible"] is False


def test_score_endpoint_rejects_out_of_range_subscore():
    response = client.post("/api/score", json={"kind": "scholarship", "subscores": {"value": 1.5}})
    assert response.status_code == 422


def test_score_endpoint_rejects_boolean_subscore():
    response = client.post("/api/score", json={"kind": "scholarship", "subscores": {"value": True}})
    assert response.status_code == 422


def test_score_endpoint_rejects_unknown_kind_and_criterion():
    assert client.post("/api/score", json={"kind": "bourse"}).status_code == 422
    response = client.post("/api/score", json={"kind": "scholarship", "subscores": {"foo": 1}})
    assert response.status_code == 422


def test_allowed_origins_from_environment(monkeypatch):
    from app.main import allowed_origins

    monkeypatch.setenv("ALLOWED_ORIGINS", "https://a.example, https://b.example/ ,")
    assert allowed_origins() == ["https://a.example", "https://b.example"]
    monkeypatch.delenv("ALLOWED_ORIGINS")
    assert allowed_origins() == ["http://localhost:3000"]


def test_cors_allows_local_frontend():
    response = client.options(
        "/api/scholarships/search",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
    refused = client.options(
        "/api/scholarships/search",
        headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in refused.headers
