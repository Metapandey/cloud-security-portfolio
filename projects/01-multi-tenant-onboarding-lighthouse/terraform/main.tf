locals {
  scope = "/subscriptions/${var.customer_subscription_id}"
}

resource "azurerm_lighthouse_definition" "this" {
  name               = var.offer_name
  description        = var.offer_description
  managing_tenant_id = var.managing_tenant_id
  scope              = local.scope

  dynamic "authorization" {
    for_each = var.authorizations
    content {
      principal_id           = authorization.value.principal_id
      principal_display_name = authorization.value.principal_display_name
      role_definition_id     = authorization.value.role_definition_id
    }
  }

  dynamic "eligible_authorization" {
    for_each = var.eligible_authorizations
    content {
      principal_id           = eligible_authorization.value.principal_id
      principal_display_name = eligible_authorization.value.principal_display_name
      role_definition_id     = eligible_authorization.value.role_definition_id

      just_in_time_access_policy {
        multi_factor_auth_provider  = "Azure"
        maximum_activation_duration = eligible_authorization.value.max_activation

        dynamic "approver" {
          for_each = eligible_authorization.value.approvers
          content {
            principal_id           = approver.value.principal_id
            principal_display_name = approver.value.principal_display_name
          }
        }
      }
    }
  }
}

resource "azurerm_lighthouse_assignment" "this" {
  scope                    = local.scope
  lighthouse_definition_id = azurerm_lighthouse_definition.this.id
}
