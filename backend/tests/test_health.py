"""Automated tests for Checkpoint 1 foundation and health-check API."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app


def test_root_endpoint() -> None:
    app = create_app()
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    payload = response.json()
    assert payload["app"] == "EchoFocus"
    assert payload["health_endpoint"] == "/api/v1/health"


def test_health_endpoint_schema_and_storage() -> None:
    app = create_app()
    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "ok"
    assert data["app_name"] == "EchoFocus"
    assert data["hardware"]["cpu_cores_logical"] >= 1
    assert data["hardware"]["ram_total_gb"] > 0
    assert data["hardware"]["disk_total_gb"] > 0

    # Lifespan startup must guarantee local storage folders exist
    assert data["storage"]["uploads_ready"] is True
    assert data["storage"]["processed_ready"] is True
    assert data["storage"]["outputs_ready"] is True
    assert data["storage"]["models_ready"] is True