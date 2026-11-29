import json
import logging
import os
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Protocol

import boto3
from fastapi import FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logger = logging.getLogger("nimbusops.api")
logging.basicConfig(level=logging.INFO, format="%(message)s")

START_TIME = time.monotonic()
AWS_REGION = os.getenv("AWS_REGION", "ap-northeast-1")
STORAGE_BACKEND = os.getenv("NIMBUSOPS_STORAGE_BACKEND", "memory").lower()
DYNAMODB_TABLE = os.getenv("DYNAMODB_TABLE", "nimbusops-prod-deployments")

ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:8080,http://127.0.0.1:8080,http://localhost:5173",
    ).split(",")
    if origin.strip()
]


class DeploymentCreate(BaseModel):
    service: str = Field(..., min_length=2, max_length=64, examples=["auth-gateway"])
    environment: str = Field(..., pattern="^(dev|staging|prod)$", examples=["prod"])
    version: str = Field(..., min_length=3, max_length=32, examples=["v1.4.2"])
    commit_sha: str = Field(..., min_length=7, max_length=40, examples=["a7e3736"])


class DeploymentRecord(DeploymentCreate):
    id: str
    status: str
    created_at: str


class DeploymentRepository(Protocol):
    backend_name: str

    def list_records(self, environment: Optional[str] = None) -> List[DeploymentRecord]: ...

    def get_record(self, deployment_id: str) -> Optional[DeploymentRecord]: ...

    def create_record(self, payload: DeploymentCreate) -> DeploymentRecord: ...


class InMemoryDeploymentRepository:
    backend_name = "memory"

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._records: List[DeploymentRecord] = [
            DeploymentRecord(
                id="dep-7f3a19c2",
                service="identity-sso-proxy",
                environment="prod",
                version="v2.3.1",
                commit_sha="47ee682",
                status="healthy",
                created_at="2026-11-27T09:15:00Z",
            ),
            DeploymentRecord(
                id="dep-4b91e08d",
                service="event-ingest-worker",
                environment="staging",
                version="v1.8.0",
                commit_sha="2bcf1b6",
                status="healthy",
                created_at="2026-11-27T11:40:00Z",
            ),
        ]

    def list_records(self, environment: Optional[str] = None) -> List[DeploymentRecord]:
        with self._lock:
            items = list(self._records)
        if environment:
            return [item for item in items if item.environment == environment]
        return items

    def get_record(self, deployment_id: str) -> Optional[DeploymentRecord]:
        with self._lock:
            for item in self._records:
                if item.id == deployment_id:
                    return item
        return None

    def create_record(self, payload: DeploymentCreate) -> DeploymentRecord:
        record = DeploymentRecord(
            id=f"dep-{uuid.uuid4().hex[:8]}",
            service=payload.service,
            environment=payload.environment,
            version=payload.version,
            commit_sha=payload.commit_sha,
            status="healthy",
            created_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        with self._lock:
            self._records.insert(0, record)
        return record


class DynamoDBDeploymentRepository:
    backend_name = "dynamodb"

    def __init__(self, table=None, table_name: str = DYNAMODB_TABLE, region: str = AWS_REGION) -> None:
        if table is not None:
            self._table = table
        else:
            dynamodb = boto3.resource("dynamodb", region_name=region)
            self._table = dynamodb.Table(table_name)

    def list_records(self, environment: Optional[str] = None) -> List[DeploymentRecord]:
        resp = self._table.scan()
        records = [DeploymentRecord(**item) for item in resp.get("Items", [])]
        if environment:
            records = [rec for rec in records if rec.environment == environment]
        records.sort(key=lambda r: r.created_at, reverse=True)
        return records

    def get_record(self, deployment_id: str) -> Optional[DeploymentRecord]:
        resp = self._table.get_item(Key={"id": deployment_id})
        item = resp.get("Item")
        return DeploymentRecord(**item) if item else None

    def create_record(self, payload: DeploymentCreate) -> DeploymentRecord:
        record = DeploymentRecord(
            id=f"dep-{uuid.uuid4().hex[:8]}",
            service=payload.service,
            environment=payload.environment,
            version=payload.version,
            commit_sha=payload.commit_sha,
            status="healthy",
            created_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        )
        self._table.put_item(Item=record.model_dump())
        return record


def build_repository() -> DeploymentRepository:
    if STORAGE_BACKEND == "dynamodb":
        return DynamoDBDeploymentRepository()
    return InMemoryDeploymentRepository()


repository: DeploymentRepository = build_repository()

_metrics_lock = threading.Lock()
_metrics = {
    "requests_total": 0,
    "errors_total": 0,
    "duration_ms_sum": 0.0,
    "deployments_created_total": 0,
}

app = FastAPI(
    title="NimbusOps Control Plane API",
    version="1.1.0",
    description=(
        "Cloud-native service health, deployment registry, and "
        "Prometheus/CloudWatch telemetry API."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Correlation-ID"],
)


@app.middleware("http")
async def structured_cloudwatch_logging(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    t0 = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - t0) * 1000, 2)
    response.headers["X-Correlation-ID"] = correlation_id

    with _metrics_lock:
        _metrics["requests_total"] += 1
        _metrics["duration_ms_sum"] += duration_ms
        if response.status_code >= 500:
            _metrics["errors_total"] += 1

    logger.info(
        json.dumps(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "correlation_id": correlation_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "latency_ms": duration_ms,
            }
        )
    )
    return response


@app.get("/healthz", tags=["probes"])
def liveness_probe():
    return {"status": "ok", "uptime_seconds": round(time.monotonic() - START_TIME, 2)}


@app.get("/readyz", tags=["probes"])
def readiness_probe():
    return {
        "status": "ready",
        "storage": repository.backend_name,
        "region": AWS_REGION,
    }


@app.get("/metrics", tags=["observability"])
def prometheus_metrics():
    with _metrics_lock:
        req_total = _metrics["requests_total"]
        err_total = _metrics["errors_total"]
        dur_sum = round(_metrics["duration_ms_sum"], 2)
        dep_total = _metrics["deployments_created_total"]

    lines = [
        "# HELP nimbusops_http_requests_total Total HTTP requests processed.",
        "# TYPE nimbusops_http_requests_total counter",
        f"nimbusops_http_requests_total {req_total}",
        "# HELP nimbusops_http_errors_total Total HTTP 5xx responses.",
        "# TYPE nimbusops_http_errors_total counter",
        f"nimbusops_http_errors_total {err_total}",
        "# HELP nimbusops_http_request_duration_ms_sum Cumulative HTTP request latency in ms.",
        "# TYPE nimbusops_http_request_duration_ms_sum counter",
        f"nimbusops_http_request_duration_ms_sum {dur_sum}",
        "# HELP nimbusops_deployments_registered_total Total deployments registered via API.",
        "# TYPE nimbusops_deployments_registered_total counter",
        f"nimbusops_deployments_registered_total {dep_total}",
        "",
    ]
    return Response(content="\n".join(lines), media_type="text/plain; version=0.0.4")


@app.get("/api/v1/deployments", response_model=List[DeploymentRecord], tags=["deployments"])
def list_deployments(environment: Optional[str] = None):
    return repository.list_records(environment=environment)


@app.post(
    "/api/v1/deployments",
    response_model=DeploymentRecord,
    status_code=status.HTTP_201_CREATED,
    tags=["deployments"],
)
def register_deployment(payload: DeploymentCreate):
    record = repository.create_record(payload)
    with _metrics_lock:
        _metrics["deployments_created_total"] += 1
    return record


@app.get("/api/v1/deployments/{deployment_id}", response_model=DeploymentRecord, tags=["deployments"])
def get_deployment(deployment_id: str):
    record = repository.get_record(deployment_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Deployment record not found")
    return record
