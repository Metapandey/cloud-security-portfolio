output "vault_id" {
  value = azurerm_recovery_services_vault.this.id
}

output "policy_ids" {
  value = { for k, p in azurerm_backup_policy_vm.tier : k => p.id }
}
