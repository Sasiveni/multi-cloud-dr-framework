variable "aws_region" {
  description = "AWS region for the primary workload"
  type        = string
  default     = "ap-south-1"
}

variable "environment" {
  description = "Deployment environment label"
  type        = string
  default     = "capstone-prod"
}

variable "project_prefix" {
  description = "Prefix used for naming AWS resources"
  type        = string
  default     = "mcdr-primary"
}

variable "db_username" {
  description = "Master username for RDS PostgreSQL"
  type        = string
  default     = "dradmin"
}

variable "db_password" {
  description = "Master password for RDS PostgreSQL (supply via TF_VAR_db_password or tfvars)"
  type        = string
  sensitive   = true
}

variable "app_image" {
  description = "Container image URI for the FastAPI backend"
  type        = string
  default     = "public.ecr.aws/docker/library/python:3.11-slim"
}
