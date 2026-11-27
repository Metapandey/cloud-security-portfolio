data "azurerm_subscription" "current" {}

locals {
  notifications = merge(
    { for t in var.actual_thresholds : "actual-${t}" => { threshold = t, type = "Actual" } },
    { for t in var.forecast_thresholds : "forecast-${t}" => { threshold = t, type = "Forecasted" } }
  )
}

resource "azurerm_consumption_budget_subscription" "monthly" {
  name            = "budget-monthly"
  subscription_id = data.azurerm_subscription.current.id

  amount     = var.monthly_budget
  time_grain = "Monthly"

  time_period {
    start_date = var.budget_start_date
  }

  dynamic "notification" {
    for_each = local.notifications
    content {
      enabled        = true
      threshold      = notification.value.threshold
      operator       = "GreaterThan"
      threshold_type = notification.value.type
      contact_emails = var.contact_emails
    }
  }
}

resource "azurerm_consumption_budget_resource_group" "group" {
  for_each          = var.resource_group_budgets
  name              = "budget-${each.key}"
  resource_group_id = "${data.azurerm_subscription.current.id}/resourceGroups/${each.key}"

  amount     = each.value
  time_grain = "Monthly"

  time_period {
    start_date = var.budget_start_date
  }

  notification {
    enabled        = true
    threshold      = 80
    operator       = "GreaterThan"
    threshold_type = "Actual"
    contact_emails = var.contact_emails
  }

  notification {
    enabled        = true
    threshold      = 100
    operator       = "GreaterThan"
    threshold_type = "Forecasted"
    contact_emails = var.contact_emails
  }
}

resource "azurerm_policy_definition" "require_tag" {
  name         = "finops-require-tag"
  policy_type  = "Custom"
  mode         = "Indexed"
  display_name = "FinOps: require a tag on resources"

  metadata = jsonencode({ category = "Cost Management" })

  parameters = jsonencode({
    tagName = {
      type     = "String"
      metadata = { displayName = "Tag name" }
    }
    effect = {
      type          = "String"
      allowedValues = ["Audit", "Deny", "Disabled"]
      defaultValue  = "Audit"
    }
  })

  policy_rule = jsonencode({
    if = {
      field  = "[concat('tags[', parameters('tagName'), ']')]"
      exists = "false"
    }
    then = {
      effect = "[parameters('effect')]"
    }
  })
}

resource "azurerm_subscription_policy_assignment" "require_tag" {
  for_each             = toset(var.required_tags)
  name                 = "finops-tag-${each.key}"
  display_name         = "FinOps: require tag ${each.key}"
  subscription_id      = data.azurerm_subscription.current.id
  policy_definition_id = azurerm_policy_definition.require_tag.id

  parameters = jsonencode({
    tagName = { value = each.key }
    effect  = { value = var.tag_policy_effect }
  })
}
