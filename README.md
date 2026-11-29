# NimbusOps

**Cloud-Native Microservice, AWS Terraform IaC & Kubernetes Deployment Stack**

[![AWS](https://img.shields.io/badge/AWS-ECS_Fargate_·_Private_VPC_·_ALB_·_DynamoDB-FF9900?style=flat-square&logo=amazonaws&logoColor=black)](./infra/terraform)
[![Terraform](https://img.shields.io/badge/Terraform-Validated_IaC-844FBA?style=flat-square&logo=terraform&logoColor=white)](./infra/terraform)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-Kustomize_&_HPA-326CE5?style=flat-square&logo=kubernetes&logoColor=white)](./infra/k8s)
[![Docker](https://img.shields.io/badge/Docker-Zero--Root_&_Caddy-2496ED?style=flat-square&logo=docker&logoColor=white)](./docker-compose.yml)
[![Python](https://img.shields.io/badge/Backend-Python_FastAPI-3776AB?style=flat-square&logo=python&logoColor=white)](./services/api)
[![TypeScript](https://img.shields.io/badge/Frontend-React_&_TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)](./services/web)
[![CI/CD](https://github.com/HaiderSalim/NimbusOps/actions/workflows/ci.yml/badge.svg)](https://github.com/HaiderSalim/NimbusOps/actions/workflows/ci.yml)

NimbusOps is an end-to-end cloud and platform engineering reference stack pairing a **Python FastAPI** service (pluggable `boto3` DynamoDB + in-memory repository adapter, Prometheus `/metrics`, CloudWatch JSON structured logging) and a strict **React + TypeScript** telemetry UI with **AWS Terraform IaC**, hardened **Kubernetes (`Kustomize` + `HPA`)** manifests, zero-root multi-stage **Docker** containers fronted by **Caddy**, and a 4-job **GitHub Actions** CI/CD pipeline with live container smoke tests.

---

## Cloud & Container Topology

```mermaid
flowchart LR
    User["HTTPS / HTTP Client"] --> Edge["Caddy / AWS ALB (:80 & TLS 1.3 :443)"]

    subgraph VPC["AWS VPC (10.20.0.0/16)"]
        subgraph Pub["Public Subnets (ALB & NAT)"]
            Edge
        end
        subgraph Priv["Private Subnets (assign_public_ip = false)"]
            API["FastAPI Service (ECS Fargate / K8s Pod)"]
            Web["React + TypeScript UI"]
        end
        Edge --> Web
        Edge --> API
        API -->|Scoped IAM Task Role| DB[("Amazon DynamoDB (PITR)")]
        API -->|Scoped IAM Task Role| Bucket[("Amazon S3 Artifacts")]
    end

    subgraph Delivery["CI/CD, IaC & Observability"]
        GHA["GitHub Actions (Ruff · Pytest · TSC · TF · Kustomize · Compose E2E)"] -->|Immutable SHA Tag| ECR["Amazon ECR (Scan on Push)"]
        TF["Terraform + Kustomize"] -->|Provision| VPC
        ECR -->|Rollout| API
    end

    API -.->|JSON Logs & /metrics| Obs["CloudWatch & Prometheus"]
```

---

## Engineering Highlights

- **Isolated Network & IAM Boundaries (`infra/terraform/`):** Provisions public ALB subnets, NAT routing, and private ECS Fargate subnets (`assign_public_ip = false`), optional ACM TLS 1.3 termination with HTTP->HTTPS redirect, `IMMUTABLE` ECR tags (`var.image_tag`), DynamoDB Point-in-Time Recovery, and separate execution vs least-privilege application IAM task roles.
- **Hardened Kubernetes Portability (`infra/k8s/`):** Kustomize overlays with `RollingUpdate` (`maxUnavailable: 0`), `HorizontalPodAutoscaler` (`autoscaling/v2`), `runAsNonRoot: true`, `readOnlyRootFilesystem: true`, dropped capabilities (`ALL`), and Prometheus scrape annotations.
- **Observable FastAPI Control Plane (`services/api/`):** Correlation-ID middleware (`X-Correlation-ID`), structured JSON logs for CloudWatch Logs Insights, Prometheus text exposition (`/metrics`), environment-scoped CORS, and unit-tested `DynamoDBDeploymentRepository` (`boto3`) + `InMemoryDeploymentRepository` adapters.
- **Verified End-to-End CI Gates (`.github/workflows/ci.yml`):** Every push executes `ruff check`, `pytest`, `tsc --noEmit`, Vite bundle builds, `terraform fmt -check` + `terraform validate`, `kubectl kustomize`, and a live `docker compose up` HTTP smoke test through Caddy.

---

## Quick Start (Local Linux / Docker Compose)

```bash
docker compose up --build -d
curl -i http://127.0.0.1:8080/healthz
curl -s http://127.0.0.1:8080/metrics
# Web UI: http://127.0.0.1:8080
```

## Repository Layout

```text
NimbusOps/
├── services/
│   ├── api/                # FastAPI service, DynamoDB/memory adapters, /metrics, Ruff & Pytest suite
│   └── web/                # React + TypeScript deployment & health telemetry UI
├── infra/
│   ├── caddy/              # Caddyfile reverse-proxy routing & security headers
│   ├── k8s/                # Hardened Kubernetes Kustomize manifests (Deployment, Service, HPA, Ingress)
│   └── terraform/          # AWS VPC (public/private + NAT), ALB, ECR, ECS Fargate, S3, DynamoDB, IAM
├── docs/
│   └── adr/                # Architecture Decision Records (0001 ECS/Caddy, 0002 K8s & DynamoDB Adapter)
├── .github/workflows/      # 4-job CI pipeline including live Docker Compose smoke verification
└── docker-compose.yml      # Local full-stack parity environment on Linux
```
