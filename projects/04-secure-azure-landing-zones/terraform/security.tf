resource "azurerm_security_center_subscription_pricing" "plans" {
  for_each      = toset(var.defender_plans)
  tier          = "Standard"
  resource_type = each.value
}

# Subscription activity log to the central workspace
resource "azurerm_monitor_diagnostic_setting" "activity_log" {
  name                       = "activity-to-log-analytics"
  target_resource_id         = "/subscriptions/${var.platform_subscription_id}"
  log_analytics_workspace_id = azurerm_log_analytics_workspace.platform.id

  dynamic "enabled_log" {
    for_each = ["Administrative", "Security", "Policy", "Alert", "ServiceHealth", "Recommendation"]
    content {
      category = enabled_log.value
    }
  }
}
