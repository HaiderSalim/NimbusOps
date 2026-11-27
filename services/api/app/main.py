import time
import uuid
import json
import logging
from datetime import datetime, timezone
from typing import List
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

logger = logging.getLogger("nimbusops.api")
logging.basicConfig(level=logging.INFO, format="%(message)s")

START_TIME = time.monotonic()

app = FastAPI(
    title="NimbusOps Control Plane API",
    version="1.0.0",
    description="Cloud-native service health, deployment registry, and latency telemetry API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class DeploymentCreate(BaseModel):
    service: str = Field(..., min_length=2, max_length=64, examples=["auth-gateway"])
    environment: str = Field(..., pattern="^(dev|staging|prod)$", examples=["prod"])
    version: str = Field(..., min_length=3, max_length=32, examples=["v1.4.2"])
    commit_sha: str = Field(..., min_length=7, max_length=40, examples=["a7e3736"])


class DeploymentRecord(DeploymentCreate):
    id: str
    status: str
    created_at: str


DEPLOYMENTS: List[DeploymentRecord] = [
    DeploymentRecord(
        id="dep-01",
        service="identity-sso-proxy",
        environment="prod",
        version="v2.3.1",
        commit_sha="47ee682",
        status="healthy",
        created_at="2026-11-27T09:15:00Z",
    ),
    DeploymentRecord(
        id="dep-02",
        service="event-ingest-worker",
        environment="staging",
        version="v1.8.0",
        commit_sha="2bcf1b6",
        status="healthy",
        created_at="2026-11-27T11:40:00Z",
    ),
]


@app.middleware("http")
async def structured_cloudwatch_logging(request: Request, call_next):
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    t0 = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - t0) * 1000, 2)
    response.headers["X-Correlation-ID"] = correlation_id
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
    return {"status": "ready", "storage": "in-memory-fallback", "region": "ap-northeast-1"}


@app.get("/api/v1/deployments", response_model=List[DeploymentRecord], tags=["deployments"])
def list_deployments(environment: str | None = None):
    if environment:
        return [d for d in DEPLOYMENTS if d.environment == environment]
    return DEPLOYMENTS


@app.post(
    "/api/v1/deployments",
    response_model=DeploymentRecord,
    status_code=status.HTTP_201_CREATED,
    tags=["deployments"],
)
def register_deployment(payload: DeploymentCreate):
    record = DeploymentRecord(
        id=f"dep-{len(DEPLOYMENTS) + 1:02d}",
        service=payload.service,
        environment=payload.environment,
        version=payload.version,
        commit_sha=payload.commit_sha,
        status="healthy",
        created_at=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    DEPLOYMENTS.insert(0, record)
    return record


@app.get("/api/v1/deployments/{deployment_id}", response_model=DeploymentRecord, tags=["deployments"])
def get_deployment(deployment_id: str):
    for record in DEPLOYMENTS:
        if record.id == deployment_id:
            return record
    raise HTTPException(status_code=404, detail="Deployment record not found")
