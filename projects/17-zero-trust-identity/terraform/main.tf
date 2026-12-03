# Groups that carry the personas. Membership is managed outside Terraform (HR feed, dynamic rules or
# entitlement management), so none is set here.
resource "azuread_group" "employees" {
  display_name     = "${var.name_prefix}-Employees"
  description      = "Managed employees. Target of the employee Conditional Access policies."
  security_enabled = true
  mail_enabled     = false
}

resource "azuread_group" "contractors" {
  display_name     = "${var.name_prefix}-Contractors-Unmanaged"
  description      = "Contractors and BYOD users. Web access with limited session controls."
  security_enabled = true
  mail_enabled     = false
}

resource "azuread_group" "admin_accounts" {
  display_name     = "${var.name_prefix}-Admin-Accounts"
  description      = "Dedicated cloud-only admin accounts. Never a day to day account."
  security_enabled = true
  mail_enabled     = false
}

resource "azuread_group" "break_glass" {
  display_name     = "${var.name_prefix}-BreakGlass"
  description      = "Two emergency access accounts. Excluded from every Conditional Access policy and watched by an alert."
  security_enabled = true
  mail_enabled     = false
}

resource "azuread_group" "exceptions" {
  display_name     = "${var.name_prefix}-CA-Exceptions"
  description      = "Time limited exceptions to MFA and device policies. Every member has an entry in the exception register with an expiry."
  security_enabled = true
  mail_enabled     = false
}

# Optional trusted location, used to protect security info registration.
resource "azuread_named_location" "trusted" {
  count        = length(var.trusted_ip_ranges) > 0 ? 1 : 0
  display_name = "${var.name_prefix} trusted egress"

  ip {
    ip_ranges = var.trusted_ip_ranges
    trusted   = true
  }
}

# Optional secretless identity for a pipeline: no client secret exists to leak or rotate.
resource "azuread_application" "pipeline" {
  count        = var.github_repo != "" ? 1 : 0
  display_name = "${var.name_prefix}-pipeline"
  owners       = [data.azuread_client_config.current.object_id]
}

resource "azuread_service_principal" "pipeline" {
  count     = var.github_repo != "" ? 1 : 0
  client_id = azuread_application.pipeline[0].client_id
  owners    = [data.azuread_client_config.current.object_id]
}

resource "azuread_application_federated_identity_credential" "pipeline" {
  count          = var.github_repo != "" ? 1 : 0
  application_id = azuread_application.pipeline[0].id
  display_name   = "github-production"
  description    = "GitHub Actions, production environment only"
  audiences      = ["api://AzureADTokenExchange"]
  issuer         = "https://token.actions.githubusercontent.com"
  subject        = "repo:${var.github_repo}:environment:production"
}
