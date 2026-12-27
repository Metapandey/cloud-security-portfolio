locals {
  name = "${var.name_prefix}-${var.environment}"
  tags = merge(var.tags, {
    environment = var.environment
    workload    = "lakehouse"
    managed_by  = "terraform"
  })

  zones = ["bronze", "silver", "gold"]
}

data "azurerm_client_config" "current" {}

resource "random_string" "suffix" {
  length  = 5
  upper   = false
  special = false
}

resource "azurerm_resource_group" "this" {
  name     = "rg-${local.name}"
  location = var.location
  tags     = local.tags
}

# ---------------------------------------------------------------- Data lake

resource "azurerm_storage_account" "lake" {
  name                = "st${var.name_prefix}${var.environment}${random_string.suffix.result}"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  tags                = local.tags

  account_kind             = "StorageV2"
  account_tier             = "Standard"
  account_replication_type = "ZRS"
  is_hns_enabled           = true # ADLS Gen2

  infrastructure_encryption_enabled = true

  network_rules {
    default_action = "Deny"
    bypass         = ["None"]
  }

  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  allow_nested_items_to_be_public = false
  public_network_access_enabled   = false

  blob_properties {
    delete_retention_policy {
      days = 14
    }
    container_delete_retention_policy {
      days = 14
    }
  }
}

# Containers are created through the Azure Resource Manager API, so this works
# even though the account has no public network path.
resource "azurerm_storage_container" "zone" {
  for_each              = toset(local.zones)
  name                  = each.key
  storage_account_id    = azurerm_storage_account.lake.id
  container_access_type = "private"
}

# ---------------------------------------------------------------- Key Vault

resource "azurerm_key_vault" "this" {
  name                = "kv-${var.name_prefix}${var.environment}${random_string.suffix.result}"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  tenant_id           = data.azurerm_client_config.current.tenant_id
  sku_name            = "standard"
  tags                = local.tags

  rbac_authorization_enabled = true
  purge_protection_enabled   = true
  network_acls {
    default_action = "Deny"
    bypass         = "None"
  }
  soft_delete_retention_days    = 30
  public_network_access_enabled = false
}

# ---------------------------------------------------------------- Private endpoints

locals {
  private_services = {
    dfs = {
      zone        = "privatelink.dfs.core.windows.net"
      resource_id = azurerm_storage_account.lake.id
      subresource = "dfs"
    }
    blob = {
      zone        = "privatelink.blob.core.windows.net"
      resource_id = azurerm_storage_account.lake.id
      subresource = "blob"
    }
    vault = {
      zone        = "privatelink.vaultcore.azure.net"
      resource_id = azurerm_key_vault.this.id
      subresource = "vault"
    }
  }
}

resource "azurerm_private_dns_zone" "this" {
  for_each            = local.private_services
  name                = each.value.zone
  resource_group_name = azurerm_resource_group.this.name
  tags                = local.tags
}

resource "azurerm_private_dns_zone_virtual_network_link" "this" {
  for_each              = local.private_services
  name                  = "link-${each.key}"
  resource_group_name   = azurerm_resource_group.this.name
  private_dns_zone_name = azurerm_private_dns_zone.this[each.key].name
  virtual_network_id    = var.virtual_network_id
  tags                  = local.tags
}

resource "azurerm_private_endpoint" "this" {
  for_each            = local.private_services
  name                = "pe-${local.name}-${each.key}"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  subnet_id           = var.private_endpoint_subnet_id
  tags                = local.tags

  private_service_connection {
    name                           = "psc-${each.key}"
    private_connection_resource_id = each.value.resource_id
    subresource_names              = [each.value.subresource]
    is_manual_connection           = false
  }

  private_dns_zone_group {
    name                 = "default"
    private_dns_zone_ids = [azurerm_private_dns_zone.this[each.key].id]
  }
}

# ---------------------------------------------------------------- Ingestion (Data Factory)

resource "azurerm_data_factory" "this" {
  name                            = "adf-${local.name}-${random_string.suffix.result}"
  location                        = azurerm_resource_group.this.location
  resource_group_name             = azurerm_resource_group.this.name
  managed_virtual_network_enabled = true
  public_network_enabled          = false
  tags                            = local.tags

  identity {
    type = "SystemAssigned"
  }
}

# ---------------------------------------------------------------- Processing (Databricks)

# The access connector gives Databricks (Unity Catalog) a managed identity for the lake.
resource "azurerm_databricks_access_connector" "this" {
  name                = "dbac-${local.name}"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  tags                = local.tags

  identity {
    type = "SystemAssigned"
  }
}

# Basic workspace. For network isolation use VNet injection with secure cluster
# connectivity and a private front end (see the README, Going further).
resource "azurerm_databricks_workspace" "this" {
  name                        = "dbw-${local.name}"
  location                    = azurerm_resource_group.this.location
  resource_group_name         = azurerm_resource_group.this.name
  sku                         = "premium"
  managed_resource_group_name = "rg-${local.name}-dbw-managed"
  tags                        = local.tags
}

# ---------------------------------------------------------------- Access (RBAC)

# Engineers read and write every zone. Scoped to the account.
resource "azurerm_role_assignment" "engineers" {
  scope                = azurerm_storage_account.lake.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = var.data_engineer_group_id
}

# Analysts read the gold zone only. Scoped to that one container.
resource "azurerm_role_assignment" "analysts_gold" {
  scope                = azurerm_storage_container.zone["gold"].id
  role_definition_name = "Storage Blob Data Reader"
  principal_id         = var.analyst_group_id
}

# The pipeline and processing identities write to the lake.
resource "azurerm_role_assignment" "adf" {
  scope                = azurerm_storage_account.lake.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_data_factory.this.identity[0].principal_id
}

resource "azurerm_role_assignment" "databricks" {
  scope                = azurerm_storage_account.lake.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_databricks_access_connector.this.identity[0].principal_id
}
