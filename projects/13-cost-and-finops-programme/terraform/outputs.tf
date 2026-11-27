output "budget_id" {
  value = azurerm_consumption_budget_subscription.monthly.id
}

output "tag_policy_assignments" {
  value = [for a in azurerm_subscription_policy_assignment.require_tag : a.id]
}
