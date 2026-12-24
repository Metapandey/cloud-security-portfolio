resource "azurerm_resource_group" "monitor" {
  name     = var.resource_group_name
  location = var.location
  tags     = var.tags
}

resource "azurerm_monitor_action_group" "page" {
  name                = "ag-${var.service}-page"
  resource_group_name = azurerm_resource_group.monitor.name
  short_name          = "${substr(var.service, 0, 6)}pg"
  tags                = var.tags

  webhook_receiver {
    name                    = "oncall-pager"
    service_uri             = var.paging_webhook_url
    use_common_alert_schema = true
  }
}

resource "azurerm_monitor_action_group" "ticket" {
  name                = "ag-${var.service}-ticket"
  resource_group_name = azurerm_resource_group.monitor.name
  short_name          = "${substr(var.service, 0, 6)}tk"
  tags                = var.tags

  email_receiver {
    name                    = "team-queue"
    email_address           = var.ticket_email
    use_common_alert_schema = true
  }
}

locals {
  alerts = {
    fast = {
      display     = "${var.service}-api availability: fast error budget burn"
      description = "Burn rate above 14.4 over 1 hour and 5 minutes. Runbook: runbooks/high-error-rate.md"
      query       = file("${path.module}/../queries/burn-rate-fast.kql")
      severity    = 1
      frequency   = "PT5M"
      window      = "PT1H"
      group       = azurerm_monitor_action_group.page.id
    }
    slow = {
      display     = "${var.service}-api availability: slow error budget burn"
      description = "Burn rate above 6 over 6 hours and 30 minutes. Opens a ticket, no page."
      query       = file("${path.module}/../queries/burn-rate-slow.kql")
      severity    = 3
      frequency   = "PT30M"
      window      = "PT6H"
      group       = azurerm_monitor_action_group.ticket.id
    }
  }
}

resource "azurerm_monitor_scheduled_query_rules_alert_v2" "burn" {
  for_each                = local.alerts
  name                    = "slo-${var.service}-availability-${each.key}-burn"
  resource_group_name     = azurerm_resource_group.monitor.name
  location                = var.location
  display_name            = each.value.display
  description             = each.value.description
  severity                = each.value.severity
  enabled                 = true
  scopes                  = [var.log_analytics_workspace_id]
  evaluation_frequency    = each.value.frequency
  window_duration         = each.value.window
  auto_mitigation_enabled = true
  tags                    = var.tags

  criteria {
    query                   = each.value.query
    time_aggregation_method = "Count"
    operator                = "GreaterThan"
    threshold               = 0

    failing_periods {
      number_of_evaluation_periods             = 1
      minimum_failing_periods_to_trigger_alert = 1
    }
  }

  action {
    action_groups = [each.value.group]
  }
}
