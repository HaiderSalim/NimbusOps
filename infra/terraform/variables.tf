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
  description = "Primary AWS region (Tokyo ap-northeast-1)"
  type        = string
  default     = "ap-northeast-1"
}

variable "vpc_cidr" {
  description = "CIDR block for isolated VPC"
  type        = string
  default     = "10.20.0.0/16"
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
