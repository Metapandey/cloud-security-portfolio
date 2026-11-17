output "cluster_name" {
  value = azurerm_kubernetes_cluster.this.name
}

output "resource_group_name" {
  value = azurerm_resource_group.this.name
}

output "oidc_issuer_url" {
  description = "Issuer URL used to create federated credentials for workload identity."
  value       = azurerm_kubernetes_cluster.this.oidc_issuer_url
}

output "acr_login_server" {
  value = azurerm_container_registry.this.login_server
}

output "log_analytics_workspace_id" {
  value = azurerm_log_analytics_workspace.this.id
}
