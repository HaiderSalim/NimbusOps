output "alb_dns_name" {
  description = "Public DNS endpoint of the Application Load Balancer"
  value       = aws_lb.main.dns_name
}

output "ecr_repository_url" {
  description = "ECR repository URI for the FastAPI container image"
  value       = aws_ecr_repository.api.repository_url
}

output "dynamodb_table_name" {
  description = "DynamoDB deployments registry table"
  value       = aws_dynamodb_table.deployments.name
}
