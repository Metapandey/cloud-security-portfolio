output "vault_id" {
  value = azurerm_recovery_services_vault.dr.id
}

output "replication_policy_id" {
  value = azurerm_site_recovery_replication_policy.a2a.id
}

output "protected_vms" {
  description = "Replicated disks per VM. Compare the count with the disks on the source VM."
  value       = { for name, vm in var.replicated_vms : name => 1 + length(vm.data_disks) }
}
