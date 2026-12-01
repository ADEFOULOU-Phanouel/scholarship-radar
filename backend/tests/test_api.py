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
