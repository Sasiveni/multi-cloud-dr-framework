resource "random_id" "suffix" {
  byte_length = 4
}

resource "azurerm_resource_group" "dr" {
  name     = "${var.project_prefix}-rg"
  location = var.azure_location

  tags = {
    Project   = "Multi-Cloud-DR-Framework"
    Role      = "WarmStandby"
    ManagedBy = "Terraform"
  }
}

# 1. Azure Monitor / Log Analytics Workspace
resource "azurerm_log_analytics_workspace" "dr" {
  name                = "${var.project_prefix}-logs-${random_id.suffix.hex}"
  location            = azurerm_resource_group.dr.location
  resource_group_name = azurerm_resource_group.dr.name
  sku                 = "PerGB2018"
  retention_in_days   = 30
}

# 2. Azure Blob Storage for Cross-Cloud Recovery Snapshots
resource "azurerm_storage_account" "dr_backups" {
  name                     = "mcdrdr${random_id.suffix.hex}"
  resource_group_name      = azurerm_resource_group.dr.name
  location                 = azurerm_resource_group.dr.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
  min_tls_version          = "TLS1_2"
}

resource "azurerm_storage_container" "snapshots" {
  name                  = "dr-snapshots"
  storage_account_id    = azurerm_storage_account.dr_backups.id
  container_access_type = "private"
}

# 3. Azure Database for PostgreSQL Flexible Server (Warm Standby Replica Target)
resource "azurerm_postgresql_flexible_server" "standby" {
  name                   = "${var.project_prefix}-pg-${random_id.suffix.hex}"
  resource_group_name    = azurerm_resource_group.dr.name
  location               = azurerm_resource_group.dr.location
  version                = "16"
  administrator_login    = var.db_admin_username
  administrator_password = var.db_admin_password
  sku_name               = "B_Standard_B1ms"
  storage_mb             = 32768
  backup_retention_days  = 7
}

resource "azurerm_postgresql_flexible_server_database" "app" {
  name      = "multicloud_dr_standby"
  server_id = azurerm_postgresql_flexible_server.standby.id
  charset   = "UTF8"
  collation = "en_US.utf8"
}

# 4. Azure Container Apps (Warm Standby: 1 min replica, auto-scale on failover)
resource "azurerm_container_app_environment" "dr" {
  name                       = "${var.project_prefix}-env"
  location                   = azurerm_resource_group.dr.location
  resource_group_name        = azurerm_resource_group.dr.name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.dr.id
}

resource "azurerm_container_app" "api_standby" {
  name                         = "${var.project_prefix}-api"
  container_app_environment_id = azurerm_container_app_environment.dr.id
  resource_group_name          = azurerm_resource_group.dr.name
  revision_mode                = "Single"

  ingress {
    external_enabled = true
    target_port      = 8000
    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }

  template {
    min_replicas = 1
    max_replicas = 3

    container {
      name   = "dr-api-standby"
      image  = var.app_image
      cpu    = 0.25
      memory = "0.5Gi"
    }
  }
}
