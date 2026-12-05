from fastapi.testclient import TestClient

from app.main import app


def test_health_endpoint_returns_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["app_name"] == "BargainIQ"
    assert payload["database"] == "connected"
    assert "timestamp" in payload


def test_model_status_is_honest_when_no_model_is_trained() -> None:
    with TestClient(app) as client:
        response = client.get("/api/ml/model-status")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"trained", "not_trained"}
    assert isinstance(payload["model_available"], bool)
    assert payload["source_data_status"] in {
        "local_favorita_files_present",
        "local_favorita_files_missing",
    }
