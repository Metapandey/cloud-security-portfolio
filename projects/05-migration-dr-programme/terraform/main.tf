resource "azurerm_resource_group" "dr" {
  name     = "rg-${var.prefix}-dr"
  location = var.target_location
  tags     = var.tags
}

resource "azurerm_recovery_services_vault" "dr" {
  name                          = "rsv-${var.prefix}-dr"
  resource_group_name           = azurerm_resource_group.dr.name
  location                      = var.target_location
  sku                           = "Standard"
  public_network_access_enabled = false
  immutability                  = "Unlocked"
  tags                          = var.tags

  identity {
    type = "SystemAssigned"
  }
}

resource "azurerm_site_recovery_replication_policy" "a2a" {
  name                                                 = "a2a-24h-60m"
  resource_group_name                                  = azurerm_resource_group.dr.name
  recovery_vault_name                                  = azurerm_recovery_services_vault.dr.name
  recovery_point_retention_in_minutes                  = var.recovery_point_retention_minutes
  application_consistent_snapshot_frequency_in_minutes = var.app_consistent_frequency_minutes
}

resource "azurerm_site_recovery_fabric" "source" {
  name                = "fabric-${var.source_location}"
  resource_group_name = azurerm_resource_group.dr.name
  recovery_vault_name = azurerm_recovery_services_vault.dr.name
  location            = var.source_location
}

resource "azurerm_site_recovery_fabric" "target" {
  name                = "fabric-${var.target_location}"
  resource_group_name = azurerm_resource_group.dr.name
  recovery_vault_name = azurerm_recovery_services_vault.dr.name
  location            = var.target_location
}

resource "azurerm_site_recovery_protection_container" "source" {
  name                 = "pc-${var.source_location}"
  resource_group_name  = azurerm_resource_group.dr.name
  recovery_vault_name  = azurerm_recovery_services_vault.dr.name
  recovery_fabric_name = azurerm_site_recovery_fabric.source.name
}

resource "azurerm_site_recovery_protection_container" "target" {
  name                 = "pc-${var.target_location}"
  resource_group_name  = azurerm_resource_group.dr.name
  recovery_vault_name  = azurerm_recovery_services_vault.dr.name
  recovery_fabric_name = azurerm_site_recovery_fabric.target.name
}

resource "azurerm_site_recovery_protection_container_mapping" "source_to_target" {
  name                                      = "map-${var.source_location}-to-${var.target_location}"
  resource_group_name                       = azurerm_resource_group.dr.name
  recovery_vault_name                       = azurerm_recovery_services_vault.dr.name
  recovery_fabric_name                      = azurerm_site_recovery_fabric.source.name
  recovery_source_protection_container_name = azurerm_site_recovery_protection_container.source.name
  recovery_target_protection_container_id   = azurerm_site_recovery_protection_container.target.id
  recovery_replication_policy_id            = azurerm_site_recovery_replication_policy.a2a.id
}

resource "azurerm_site_recovery_network_mapping" "vnet" {
  count                       = var.source_network_id != "" && var.target_network_id != "" ? 1 : 0
  name                        = "netmap-${var.source_location}-to-${var.target_location}"
  resource_group_name         = azurerm_resource_group.dr.name
  recovery_vault_name         = azurerm_recovery_services_vault.dr.name
  source_recovery_fabric_name = azurerm_site_recovery_fabric.source.name
  target_recovery_fabric_name = azurerm_site_recovery_fabric.target.name
  source_network_id           = var.source_network_id
  target_network_id           = var.target_network_id
}

# Cache storage in the SOURCE region. Replication writes changes here before they move to the target.
resource "random_string" "cache" {
  length  = 6
  special = false
  upper   = false
}

resource "azurerm_storage_account" "cache" {
  name                              = "st${var.prefix}asrcache${random_string.cache.result}"
  resource_group_name               = azurerm_resource_group.dr.name
  location                          = var.source_location
  account_tier                      = "Standard"
  account_replication_type          = "LRS"
  infrastructure_encryption_enabled = true

  network_rules {
    default_action = "Deny"
    bypass         = ["AzureServices"]
  }

  min_tls_version                 = "TLS1_2"
  allow_nested_items_to_be_public = false
  https_traffic_only_enabled      = true
  default_to_oauth_authentication = true
  tags                            = var.tags
}

resource "azurerm_site_recovery_replicated_vm" "vm" {
  for_each                                  = var.replicated_vms
  name                                      = each.key
  resource_group_name                       = azurerm_resource_group.dr.name
  recovery_vault_name                       = azurerm_recovery_services_vault.dr.name
  source_recovery_fabric_name               = azurerm_site_recovery_fabric.source.name
  source_vm_id                              = each.value.vm_id
  recovery_replication_policy_id            = azurerm_site_recovery_replication_policy.a2a.id
  source_recovery_protection_container_name = azurerm_site_recovery_protection_container.source.name
  target_resource_group_id                  = azurerm_resource_group.dr.id
  target_recovery_fabric_id                 = azurerm_site_recovery_fabric.target.id
  target_recovery_protection_container_id   = azurerm_site_recovery_protection_container.target.id
  target_network_id                         = var.target_network_id

  # The OS disk and every data disk. Site Recovery replicates only the disks listed here.
  dynamic "managed_disk" {
    for_each = concat([{ id = each.value.os_disk_id, type = each.value.os_disk_type }], each.value.data_disks)
    content {
      disk_id                    = managed_disk.value.id
      staging_storage_account_id = azurerm_storage_account.cache.id
      target_resource_group_id   = azurerm_resource_group.dr.id
      target_disk_type           = managed_disk.value.type
      target_replica_disk_type   = managed_disk.value.type
    }
  }

  network_interface {
    source_network_interface_id = each.value.nic_id
    target_subnet_name          = each.value.target_subnet_name
  }

  depends_on = [
    azurerm_site_recovery_protection_container_mapping.source_to_target,
    azurerm_site_recovery_network_mapping.vnet,
  ]
}

resource "azurerm_monitor_diagnostic_setting" "vault" {
  count                          = var.log_analytics_workspace_id == "" ? 0 : 1
  name                           = "vault-to-law"
  target_resource_id             = azurerm_recovery_services_vault.dr.id
  log_analytics_workspace_id     = var.log_analytics_workspace_id
  log_analytics_destination_type = "Dedicated"

  dynamic "enabled_log" {
    for_each = ["AzureSiteRecoveryJobs", "AzureSiteRecoveryEvents", "AzureSiteRecoveryReplicatedItems", "AzureSiteRecoveryReplicationStats", "AzureSiteRecoveryRecoveryPoints"]
    content {
      category = enabled_log.value
    }
  }
}
