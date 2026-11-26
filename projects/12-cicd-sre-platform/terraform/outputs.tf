output "page_action_group_id" {
  value = azurerm_monitor_action_group.page.id
}

output "alert_ids" {
  value = { for k, a in azurerm_monitor_scheduled_query_rules_alert_v2.burn : k => a.id }
}
