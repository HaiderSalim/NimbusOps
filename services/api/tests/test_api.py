from fastapi.testclient import TestClient

from app.main import (
    DeploymentCreate,
    DynamoDBDeploymentRepository,
    app,
)

client = TestClient(app)


class FakeDynamoTable:
    def __init__(self) -> None:
        self.items: dict[str, dict] = {}

    def put_item(self, Item: dict) -> dict:
        self.items[Item["id"]] = dict(Item)
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    def get_item(self, Key: dict) -> dict:
        item = self.items.get(Key["id"])
        return {"Item": item} if item else {}

    def scan(self) -> dict:
        return {"Items": list(self.items.values())}


def test_liveness_and_correlation_header():
    res = client.get("/healthz", headers={"X-Correlation-ID": "req-trace-001"})
    assert res.status_code == 200
    assert res.json()["status"] == "ok"
    assert res.headers["X-Correlation-ID"] == "req-trace-001"


def test_readiness_probe():
    res = client.get("/readyz")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ready"
    assert body["storage"] in ("memory", "dynamodb")


def test_prometheus_metrics_exposition():
    client.get("/healthz")
    res = client.get("/metrics")
    assert res.status_code == 200
    assert "nimbusops_http_requests_total" in res.text
    assert "nimbusops_deployments_registered_total" in res.text


def test_register_fetch_and_filter_deployments():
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
    assert created["id"].startswith("dep-")

    single_res = client.get(f"/api/v1/deployments/{created['id']}")
    assert single_res.status_code == 200
    assert single_res.json()["commit_sha"] == "9f8e7d6"

    list_res = client.get("/api/v1/deployments?environment=prod")
    assert list_res.status_code == 200
    services = [item["service"] for item in list_res.json()]
    assert "audit-log-shipper" in services


def test_missing_deployment_returns_404():
    res = client.get("/api/v1/deployments/dep-nonexistent")
    assert res.status_code == 404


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


def test_cors_blocks_unlisted_origin():
    res = client.options(
        "/api/v1/deployments",
        headers={
            "Origin": "https://evil.example.com",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert res.headers.get("access-control-allow-origin") != "*"


def test_dynamodb_repository_adapter_crud():
    fake_table = FakeDynamoTable()
    repo = DynamoDBDeploymentRepository(table=fake_table)

    created = repo.create_record(
        DeploymentCreate(
            service="billing-worker",
            environment="staging",
            version="v2.0.4",
            commit_sha="81ab29f",
        )
    )
    fetched = repo.get_record(created.id)
    assert fetched is not None
    assert fetched.service == "billing-worker"

    staging_items = repo.list_records(environment="staging")
    assert len(staging_items) == 1
    assert staging_items[0].commit_sha == "81ab29f"
    assert repo.list_records(environment="prod") == []
