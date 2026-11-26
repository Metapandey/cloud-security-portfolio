output "vault_id" {
  value = azurerm_recovery_services_vault.dr.id
}

output "replication_policy_id" {
  value = azurerm_site_recovery_replication_policy.a2a.id
}

output "protected_vms" {
  value = keys(azurerm_site_recovery_replicated_vm.vm)
}
