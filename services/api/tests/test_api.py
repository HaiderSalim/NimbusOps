from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_liveness_and_correlation_header():
    res = client.get("/healthz", headers={"X-Correlation-ID": "req-tokyo-001"})
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert res.headers["X-Correlation-ID"] == "req-tokyo-001"


def test_readiness_probe():
    res = client.get("/readyz")
    assert res.status_code == 200
    assert res.json()["region"] == "ap-northeast-1"


def test_register_and_filter_deployments():
    create_res = client.post(
        "/api/v1/deployments",
        json={
            "service": "audit-log-shipper",
            "environment": "prod",
            "version": "v1.1.0",
            "commit_sha": "9f8e7d6",
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["service"] == "audit-log-shipper"

    list_res = client.get("/api/v1/deployments?environment=prod")
    assert list_res.status_code == 200
    services = [item["service"] for item in list_res.json()]
    assert "audit-log-shipper" in services


def test_invalid_environment_rejected():
    res = client.post(
        "/api/v1/deployments",
        json={
            "service": "bad-env-svc",
            "environment": "qa-invalid",
            "version": "v0.1.0",
            "commit_sha": "1234567",
        },
    )
    assert res.status_code == 422
