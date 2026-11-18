output "storage_account_name" {
  value = azurerm_storage_account.lake.name
}

output "lake_dfs_endpoint" {
  value = azurerm_storage_account.lake.primary_dfs_endpoint
}

output "databricks_workspace_url" {
  value = azurerm_databricks_workspace.this.workspace_url
}

output "databricks_access_connector_id" {
  description = "Use this when creating the Unity Catalog storage credential."
  value       = azurerm_databricks_access_connector.this.id
}

output "data_factory_name" {
  value = azurerm_data_factory.this.name
}

output "key_vault_name" {
  value = azurerm_key_vault.this.name
}
