variable "azure_location" {
  description = "Azure region for the warm-standby recovery environment"
  type        = string
  default     = "centralindia"
}

variable "project_prefix" {
  description = "Prefix used for naming Azure resources"
  type        = string
  default     = "mcdr-standby"
}

variable "db_admin_username" {
  description = "Admin username for Azure Database for PostgreSQL"
  type        = string
  default     = "dradmin"
}

variable "db_admin_password" {
  description = "Admin password (supply via TF_VAR_db_admin_password)"
  type        = string
  sensitive   = true
}

variable "app_image" {
  description = "Container image for the warm-standby Container App"
  type        = string
  default     = "mcr.microsoft.com/azuredocs/containerapps-helloworld:latest"
}
