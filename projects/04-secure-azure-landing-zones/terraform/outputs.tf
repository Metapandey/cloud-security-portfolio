output "root_management_group_id" {
  value = var.deploy_management_groups ? azurerm_management_group.root[0].id : null
}

output "log_analytics_workspace_id" {
  value = azurerm_log_analytics_workspace.platform.id
}

output "hub_vnet_id" {
  value = azurerm_virtual_network.hub.id
}

output "spoke_vnet_id" {
  value = azurerm_virtual_network.spoke.id
}

output "key_vault_uri" {
  value = azurerm_key_vault.platform.vault_uri
}

output "firewall_private_ip" {
  value = var.deploy_firewall ? azurerm_firewall.hub[0].ip_configuration[0].private_ip_address : null
}
