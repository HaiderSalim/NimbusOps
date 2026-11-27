# ADR 0001: Serverless Containers on AWS ECS Fargate & Caddy Local Gateway

- **Status:** Accepted
- **Date:** 2026-11-27

## Context

NimbusOps pairs a stateless Python FastAPI backend and a React + TypeScript single-page UI with automated cloud provisioning and CI/CD. We needed a compute and edge routing design that keeps operational overhead low for a small engineering team while preserving container portability, strict security boundaries, and deterministic local parity on Linux.

## Decision

1. **Compute (`AWS ECS Fargate` over raw `EC2` or `EKS`):**
   - Eliminates host OS patching and cluster control-plane base costs while supporting standard OCI Docker images, IAM task roles, and `awsvpc` security-group isolation per service.
2. **Local Edge Routing (`Caddy` in `docker-compose.yml`):**
   - Mirrors path-based ALB routing (`/api/*` -> `api:8000`, `/*` -> `web:8080`) in 25 lines of declarative config without CORS workarounds in production code.
3. **Immutable Image Tags & Vulnerability Scanning (`Amazon ECR`):**
   - Enforces `IMMUTABLE` tags and `scan_on_push = true` in Terraform so rollbacks reference deterministic commit digests.
4. **Structured Observability (`CloudWatch Logs` + `X-Correlation-ID`):**
   - Every HTTP request emits single-line JSON telemetry (`correlation_id`, `latency_ms`, `status_code`) directly queryable in CloudWatch Logs Insights.

## Trade-Offs

- Fargate carries slightly higher per-vCPU-hour pricing than reserved EC2 instances under flat 24/7 saturation, and cold task provisioning takes ~15–25 seconds during scale-out events. For bursty control-plane and API workloads, reduced operational toil outweighs raw instance savings.
