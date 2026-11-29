# ADR 0002: Pluggable DynamoDB Storage Adapter & Kubernetes Kustomize Portability

- **Status:** Accepted
- **Date:** 2026-11-29

## Context

NimbusOps must run identically on a developer laptop (`docker compose up` with zero cloud credentials), on AWS ECS Fargate inside isolated private subnets backed by DynamoDB, and on standard Kubernetes clusters (`k3s`, `EKS`, `GKE`) with strict pod security contexts.

## Decision

1. **Repository Storage Adapter (`NIMBUSOPS_STORAGE_BACKEND`):**
   - `services/api/app/main.py` separates HTTP routing from persistence via `DeploymentRepository`.
   - `memory` mode runs out-of-the-box for local Docker Compose and E2E CI smoke tests; `dynamodb` mode activates `boto3` CRUD against `aws_dynamodb_table.deployments` using least-privilege IAM task roles (`ecs_task_role`).
2. **Private Fargate Subnets & Immutable Image Tags in Terraform:**
   - ECS Fargate tasks execute inside private subnets (`private_a`, `private_c`, `assign_public_ip = false`) routed via NAT Gateway, receiving ingress exclusively from the public Application Load Balancer security group (`:80` / TLS 1.3 `:443`).
   - Task definitions bind parameterized immutable image tags (`var.image_tag`) rather than mutable `:latest` tags so rollbacks remain deterministic against `IMMUTABLE` ECR repositories.
3. **Hardened Kubernetes Manifests (`infra/k8s/`):**
   - Ships declarative Kustomize resources (`Deployment`, `Service`, `HorizontalPodAutoscaler`, `Ingress`) enforcing `runAsNonRoot: true`, `readOnlyRootFilesystem: true`, dropped Linux capabilities (`ALL`), rolling zero-downtime updates (`maxUnavailable: 0`), and Prometheus `/metrics` scrape annotations.
