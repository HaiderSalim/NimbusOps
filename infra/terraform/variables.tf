variable "project_name" {
  description = "Base identifier for NimbusOps AWS resources"
  type        = string
  default     = "nimbusops"
}

variable "environment" {
  description = "Deployment stage (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "aws_region" {
  description = "Primary AWS region"
  type        = string
  default     = "ap-northeast-1"
}

variable "vpc_cidr" {
  description = "CIDR block for isolated VPC"
  type        = string
  default     = "10.20.0.0/16"
}

variable "image_tag" {
  description = "Immutable container tag (e.g. Git commit SHA) deployed to ECS Fargate"
  type        = string
  default     = "v1.1.0"
}

variable "acm_certificate_arn" {
  description = "Optional ACM TLS certificate ARN for HTTPS :443 ALB listener"
  type        = string
  default     = ""
}

variable "api_cpu" {
  description = "Fargate CPU units for FastAPI task"
  type        = number
  default     = 256
}

variable "api_memory" {
  description = "Fargate memory (MiB) for FastAPI task"
  type        = number
  default     = 512
}
