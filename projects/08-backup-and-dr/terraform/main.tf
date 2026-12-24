resource "azurerm_resource_group" "backup" {
  name     = "rg-contoso-backup"
  location = var.location
  tags     = var.tags
}

resource "azurerm_recovery_services_vault" "this" {
  name                         = var.vault_name
  resource_group_name          = azurerm_resource_group.backup.name
  location                     = var.location
  sku                          = "Standard"
  storage_mode_type            = var.storage_mode
  cross_region_restore_enabled = var.storage_mode == "GeoRedundant"
  immutability                 = "Unlocked"
  tags                         = var.tags

  identity {
    type = "SystemAssigned"
  }
}

resource "azurerm_backup_policy_vm" "tier" {
  for_each                       = var.tiers
  name                           = "vm-${each.key}"
  resource_group_name            = azurerm_resource_group.backup.name
  recovery_vault_name            = azurerm_recovery_services_vault.this.name
  timezone                       = "UTC"
  policy_type                    = each.value.frequency_hours < 24 ? "V2" : "V1"
  instant_restore_retention_days = each.value.instant_restore_ds

  backup {
    frequency     = each.value.frequency_hours < 24 ? "Hourly" : "Daily"
    time          = each.value.run_time
    hour_interval = each.value.frequency_hours < 24 ? each.value.frequency_hours : null
    hour_duration = each.value.frequency_hours < 24 ? 24 : null
  }

  retention_daily {
    count = each.value.daily_days
  }

  retention_weekly {
    count    = each.value.weekly_weeks
    weekdays = ["Sunday"]
  }

  dynamic "retention_monthly" {
    for_each = each.value.monthly_months > 0 ? [1] : []
    content {
      count    = each.value.monthly_months
      weekdays = ["Sunday"]
      weeks    = ["First"]
    }
  }
}

resource "azurerm_backup_protected_vm" "vm" {
  for_each            = var.protected_vms
  resource_group_name = azurerm_resource_group.backup.name
  recovery_vault_name = azurerm_recovery_services_vault.this.name
  source_vm_id        = each.value.vm_id
  backup_policy_id    = azurerm_backup_policy_vm.tier[each.value.tier].id
}

resource "azurerm_monitor_diagnostic_setting" "vault" {
  count                          = var.log_analytics_workspace_id == "" ? 0 : 1
  name                           = "to-log-analytics"
  target_resource_id             = azurerm_recovery_services_vault.this.id
  log_analytics_workspace_id     = var.log_analytics_workspace_id
  log_analytics_destination_type = "Dedicated"

  dynamic "enabled_log" {
    for_each = [
      "CoreAzureBackup", "AddonAzureBackupJobs", "AddonAzureBackupPolicy", "AddonAzureBackupProtectedInstance",
      "AddonAzureBackupStorage", "AzureSiteRecoveryJobs", "AzureSiteRecoveryReplicatedItems",
      "AzureSiteRecoveryReplicationStats", "AzureSiteRecoveryRecoveryPoints",
    ]
    content {
      category = enabled_log.value
    }
  }
}
