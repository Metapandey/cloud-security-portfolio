locals {
  storage_name         = substr(replace("${var.prefix}fsl", "-", ""), 0, 24)
  use_private_endpoint = var.private_endpoint_subnet_id != ""
}

resource "azurerm_resource_group" "avd" {
  name     = "rg-${var.prefix}"
  location = var.location
  tags     = var.tags
}

resource "azurerm_virtual_desktop_host_pool" "this" {
  name                     = "${var.prefix}-hp"
  resource_group_name      = azurerm_resource_group.avd.name
  location                 = var.location
  type                     = "Pooled"
  load_balancer_type       = "DepthFirst"
  maximum_sessions_allowed = var.max_sessions_per_host
  preferred_app_group_type = "Desktop"
  start_vm_on_connect      = true
  validate_environment     = false
  custom_rdp_properties    = "targetisaadjoined:i:1;enablerdsaadauth:i:1;drivestoredirect:s:;redirectclipboard:i:0;audiocapturemode:i:1;camerastoredirect:s:*"
  tags                     = var.tags
}

resource "azurerm_virtual_desktop_application_group" "desktop" {
  name                = "${var.prefix}-dag"
  resource_group_name = azurerm_resource_group.avd.name
  location            = var.location
  type                = "Desktop"
  host_pool_id        = azurerm_virtual_desktop_host_pool.this.id
  friendly_name       = "Contoso desktop"
  tags                = var.tags
}

resource "azurerm_virtual_desktop_workspace" "this" {
  name                = "${var.prefix}-ws"
  resource_group_name = azurerm_resource_group.avd.name
  location            = var.location
  friendly_name       = "Contoso workspace"
  tags                = var.tags
}

resource "azurerm_virtual_desktop_workspace_application_group_association" "this" {
  workspace_id         = azurerm_virtual_desktop_workspace.this.id
  application_group_id = azurerm_virtual_desktop_application_group.desktop.id
}

resource "azurerm_role_assignment" "users" {
  scope                = azurerm_virtual_desktop_application_group.desktop.id
  role_definition_name = "Desktop Virtualization User"
  principal_id         = var.user_group_object_id
}

# The Azure Virtual Desktop service principal needs power rights for the scaling plan and start on connect.
data "azuread_service_principal" "avd" {
  client_id = "9cdead84-a844-4324-93f2-b2e6bb768d07"
}

resource "azurerm_role_assignment" "avd_power" {
  scope                = azurerm_resource_group.avd.id
  role_definition_name = "Desktop Virtualization Power On Off Contributor"
  principal_id         = data.azuread_service_principal.avd.object_id
}

resource "azurerm_virtual_desktop_scaling_plan" "this" {
  name                = "${var.prefix}-sp"
  resource_group_name = azurerm_resource_group.avd.name
  location            = var.location
  time_zone           = var.scaling_time_zone
  exclusion_tag       = "no-autoscale"
  tags                = var.tags

  schedule {
    name                                 = "weekdays"
    days_of_week                         = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    ramp_up_start_time                   = "07:00"
    ramp_up_load_balancing_algorithm     = "BreadthFirst"
    ramp_up_minimum_hosts_percent        = 25
    ramp_up_capacity_threshold_percent   = 60
    peak_start_time                      = "09:00"
    peak_load_balancing_algorithm        = "DepthFirst"
    ramp_down_start_time                 = "17:30"
    ramp_down_load_balancing_algorithm   = "DepthFirst"
    ramp_down_minimum_hosts_percent      = 10
    ramp_down_capacity_threshold_percent = 90
    ramp_down_force_logoff_users         = false
    ramp_down_wait_time_minutes          = 30
    ramp_down_notification_message       = "This desktop will shut down soon. Save your work and sign out."
    ramp_down_stop_hosts_when            = "ZeroSessions"
    off_peak_start_time                  = "20:00"
    off_peak_load_balancing_algorithm    = "DepthFirst"
  }

  host_pool {
    hostpool_id          = azurerm_virtual_desktop_host_pool.this.id
    scaling_plan_enabled = true
  }

  depends_on = [azurerm_role_assignment.avd_power]
}

resource "azurerm_storage_account" "profiles" {
  name                              = local.storage_name
  resource_group_name               = azurerm_resource_group.avd.name
  location                          = var.location
  account_kind                      = "FileStorage"
  account_tier                      = "Premium"
  account_replication_type          = "ZRS"
  infrastructure_encryption_enabled = true

  network_rules {
    default_action = "Deny"
    bypass         = ["None"]
  }

  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  allow_nested_items_to_be_public = false
  public_network_access_enabled   = false
  shared_access_key_enabled       = false
  tags                            = var.tags

  azure_files_authentication {
    directory_type = "AADKERB"
  }

  share_properties {
    retention_policy {
      days = 14
    }
  }
}

resource "azurerm_storage_share" "profiles" {
  name               = "profiles"
  storage_account_id = azurerm_storage_account.profiles.id
  quota              = var.profile_share_gib
  enabled_protocol   = "SMB"
}

# Without this role nobody can open the share, and the FSLogix settings then block sign-in.
# Folder permissions (NTFS) are set once by hand, see the README.
resource "azurerm_role_assignment" "profile_users" {
  scope                = azurerm_storage_account.profiles.id
  role_definition_name = "Storage File Data SMB Share Contributor"
  principal_id         = var.user_group_object_id
}

resource "azurerm_private_endpoint" "files" {
  count               = local.use_private_endpoint ? 1 : 0
  name                = "${local.storage_name}-file-pe"
  resource_group_name = azurerm_resource_group.avd.name
  location            = var.location
  subnet_id           = var.private_endpoint_subnet_id
  tags                = var.tags

  private_service_connection {
    name                           = "file"
    private_connection_resource_id = azurerm_storage_account.profiles.id
    subresource_names              = ["file"]
    is_manual_connection           = false
  }

  dynamic "private_dns_zone_group" {
    for_each = var.file_private_dns_zone_id == "" ? [] : [1]
    content {
      name                 = "default"
      private_dns_zone_ids = [var.file_private_dns_zone_id]
    }
  }
}

resource "azurerm_monitor_diagnostic_setting" "host_pool" {
  count                      = var.log_analytics_workspace_id == "" ? 0 : 1
  name                       = "to-log-analytics"
  target_resource_id         = azurerm_virtual_desktop_host_pool.this.id
  log_analytics_workspace_id = var.log_analytics_workspace_id

  dynamic "enabled_log" {
    for_each = ["Checkpoint", "Error", "Management", "Connection", "HostRegistration", "AgentHealthStatus", "AutoscaleEvaluationPooled"]
    content {
      category = enabled_log.value
    }
  }
}

resource "azurerm_monitor_diagnostic_setting" "workspace" {
  count                      = var.log_analytics_workspace_id == "" ? 0 : 1
  name                       = "to-log-analytics"
  target_resource_id         = azurerm_virtual_desktop_workspace.this.id
  log_analytics_workspace_id = var.log_analytics_workspace_id

  dynamic "enabled_log" {
    for_each = ["Checkpoint", "Error", "Management", "Feed"]
    content {
      category = enabled_log.value
    }
  }
}
