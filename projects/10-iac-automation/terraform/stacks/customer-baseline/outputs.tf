output "resource_group" {
  value = azurerm_resource_group.workload.name
}

output "vnet_id" {
  value = module.network.vnet_id
}

output "storage_account" {
  value = module.storage.name
}
