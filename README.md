# NimbusOps

**Cloud-Native Full-Stack Microservice & AWS Infrastructure-as-Code Blueprint**

[![AWS](https://img.shields.io/badge/AWS-ECS_Fargate_·_VPC_·_ALB_·_S3-FF9900?style=flat-square&logo=amazonaws&logoColor=black)](https://aws.amazon.com/)
[![Terraform](https://img.shields.io/badge/Terraform-Modular_IaC-844FBA?style=flat-square&logo=terraform&logoColor=white)](./infra/terraform)
[![Docker](https://img.shields.io/badge/Docker-Multi--Stage_&_Caddy-2496ED?style=flat-square&logo=docker&logoColor=white)](./docker-compose.yml)
[![Python](https://img.shields.io/badge/Backend-Python_FastAPI-3776AB?style=flat-square&logo=python&logoColor=white)](./services/api)
[![TypeScript](https://img.shields.io/badge/Frontend-React_&_TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)](./services/web)
[![CI/CD](https://github.com/HaiderSalim/NimbusOps/actions/workflows/ci.yml/badge.svg)](https://github.com/HaiderSalim/NimbusOps/actions/workflows/ci.yml)

NimbusOps is a reference cloud-native deployment and application architecture pairing a **Python REST microservice** and **React + TypeScript observability dashboard** with multi-stage **Docker** containers, a **Caddy** reverse proxy, modular **Terraform** Infrastructure-as-Code for **AWS**, and automated **GitHub Actions** CI/CD pipelines.

---

## Target Cloud & Deployment Architecture

```mermaid
flowchart LR
    User["HTTPS Client"] --> Caddy["Caddy / AWS ALB"]

    subgraph VPC["AWS VPC (Public & Private Subnets)"]
        Caddy --> Web["React + TypeScript UI (S3 / Fargate)"]
        Caddy --> API["Python FastAPI Service (ECS Fargate)"]
        API --> DB[("Amazon DynamoDB / PostgreSQL")]
        API --> Bucket[("Amazon S3 Artifacts")]
    end

    subgraph DevOps["CI/CD & Infrastructure as Code"]
        GHA["GitHub Actions (Lint · Test · Build)"] -->|Push Image| ECR["Amazon ECR"]
        TF["Terraform Modules (VPC · ECS · IAM)"] -->|Provision| VPC
        ECR -->|Deploy Task| API
    end

    API -.->|Structured JSON Logs| CW["AWS CloudWatch"]
```

---

## Architectural Design Highlights

- **Separation of App & Infrastructure Lifecycles:** Modular Terraform stacks (`networking`, `ecr`, `ecs-fargate`, `storage`) decouple stateful AWS resources (`VPC`, `S3`, `DynamoDB`) from stateless container rollouts (`ECR` + `ECS` task definitions).
- **Zero-Root Multi-Stage Containers:** Distroless/slim multi-stage `Dockerfile` builds fronted locally by **Caddy** for automatic TLS and path-based reverse proxying (`/api/*` -> Python backend, `/*` -> TypeScript SPA).
- **Automated Quality & Infrastructure Gates:** GitHub Actions workflows enforce `ruff`/`pytest` on Python endpoints, `tsc --noEmit` on TypeScript components, `terraform fmt -check` & `terraform validate` on IaC modules, and reproducible Docker image builds.
- **Structured Telemetry:** Correlation-ID request middleware emitting JSON logs compatible with **AWS CloudWatch Logs Insights**.

---

## Repository Layout

```text
NimbusOps/
├── services/
│   ├── api/                # Python FastAPI REST service, health probes & unit tests
│   └── web/                # React + TypeScript deployment & health telemetry UI
├── infra/
│   ├── caddy/              # Caddyfile reverse-proxy routing configuration
│   └── terraform/          # Modular AWS IaC (VPC, ALB, ECR, ECS Fargate, S3, DynamoDB)
├── docs/
│   └── adr/                # Architecture Decision Records (Fargate vs EC2, Caddy, IaC state)
├── .github/workflows/      # Automated CI/CD & Terraform validation pipelines
└── docker-compose.yml      # Local full-stack parity environment on Linux
```
