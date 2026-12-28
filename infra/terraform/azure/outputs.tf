output "resource_group_name" {
  value = azurerm_resource_group.dr.name
}

output "storage_account_name" {
  value = azurerm_storage_account.dr_backups.name
}

output "postgresql_fqdn" {
  value = azurerm_postgresql_flexible_server.standby.fqdn
}

output "container_app_fqdn" {
  value = azurerm_container_app.api_standby.latest_revision_fqdn
}
