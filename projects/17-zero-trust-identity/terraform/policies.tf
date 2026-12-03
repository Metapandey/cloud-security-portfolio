# Conditional Access policies. Every policy excludes the break-glass group. Every policy starts in
# the state set by var.policy_state, which defaults to report-only.

locals {
  break_glass = azuread_group.break_glass.object_id
  # The exception group is excluded from MFA and device policies only, never from the legacy block
  # or the admin policy.
  exceptions = azuread_group.exceptions.object_id
}

# CA001 Block legacy authentication for everyone.
resource "azuread_conditional_access_policy" "ca001_block_legacy" {
  display_name = "CA001 Block legacy authentication"
  state        = lookup(var.state_overrides, "CA001", var.policy_state)

  conditions {
    client_app_types = ["exchangeActiveSync", "other"]

    applications {
      included_applications = ["All"]
    }

    users {
      included_users  = ["All"]
      excluded_groups = [local.break_glass]
    }
  }

  grant_controls {
    operator          = "OR"
    built_in_controls = ["block"]
  }
}

# CA002 Administrator roles need phishing-resistant MFA on every app.
resource "azuread_conditional_access_policy" "ca002_admins" {
  display_name = "CA002 Admins require phishing-resistant MFA"
  state        = lookup(var.state_overrides, "CA002", var.policy_state)

  conditions {
    client_app_types = ["all"]

    applications {
      included_applications = ["All"]
    }

    users {
      included_roles  = var.admin_role_ids
      excluded_groups = [local.break_glass]
    }
  }

  grant_controls {
    operator                          = "OR"
    authentication_strength_policy_id = var.phishing_resistant_strength_id
  }
}

# CA003 Employees need MFA on every app.
resource "azuread_conditional_access_policy" "ca003_employees_mfa" {
  display_name = "CA003 Employees require MFA on all apps"
  state        = lookup(var.state_overrides, "CA003", var.policy_state)

  conditions {
    client_app_types = ["all"]

    applications {
      included_applications = ["All"]
    }

    users {
      included_groups = [azuread_group.employees.object_id]
      excluded_groups = [local.break_glass, local.exceptions]
    }
  }

  grant_controls {
    operator                          = "OR"
    authentication_strength_policy_id = var.mfa_strength_id
  }
}

# CA004 Guests and external users need MFA on every app.
resource "azuread_conditional_access_policy" "ca004_guests_mfa" {
  display_name = "CA004 Guests require MFA on all apps"
  state        = lookup(var.state_overrides, "CA004", var.policy_state)

  conditions {
    client_app_types = ["all"]

    applications {
      included_applications = ["All"]
    }

    users {
      included_guests_or_external_users {
        guest_or_external_user_types = ["b2bCollaborationGuest", "b2bCollaborationMember"]

        external_tenants {
          membership_kind = "all"
        }
      }

      excluded_groups = [local.break_glass]
    }
  }

  grant_controls {
    operator                          = "OR"
    authentication_strength_policy_id = var.mfa_strength_id
  }
}

# CA005 Browser sessions from devices that are not compliant get limited controls: no download,
# print or sync where the app supports it. This lets contractors and BYOD users work without
# receiving a copy of the data.
resource "azuread_conditional_access_policy" "ca005_limit_unmanaged" {
  display_name = "CA005 Limit web access from unmanaged devices"
  state        = lookup(var.state_overrides, "CA005", var.policy_state)

  conditions {
    client_app_types = ["browser"]

    applications {
      included_applications = var.sensitive_apps
    }

    devices {
      filter {
        mode = "exclude"
        rule = "device.isCompliant -eq True"
      }
    }

    users {
      included_users  = ["All"]
      excluded_groups = [local.break_glass]
    }
  }

  session_controls {
    application_enforced_restrictions_enabled = true
  }
}

# CA006 Desktop and mobile apps, which cannot be limited like a browser, need a compliant device.
resource "azuread_conditional_access_policy" "ca006_native_apps" {
  display_name = "CA006 Native apps require a compliant device"
  state        = lookup(var.state_overrides, "CA006", var.policy_state)

  conditions {
    client_app_types = ["mobileAppsAndDesktopClients"]

    applications {
      included_applications = var.sensitive_apps
    }

    users {
      included_groups = [azuread_group.employees.object_id, azuread_group.contractors.object_id]
      excluded_groups = [local.break_glass, local.exceptions]
    }
  }

  grant_controls {
    operator          = "OR"
    built_in_controls = ["compliantDevice"]
  }
}

# CA007 Registering MFA methods is only allowed from a trusted location. Created only when
# trusted_ip_ranges is set, because the policy would block everyone otherwise.
resource "azuread_conditional_access_policy" "ca007_register_security_info" {
  count        = length(var.trusted_ip_ranges) > 0 ? 1 : 0
  display_name = "CA007 Register security info from trusted locations only"
  state        = lookup(var.state_overrides, "CA007", var.policy_state)

  conditions {
    client_app_types = ["all"]

    applications {
      included_user_actions = ["urn:user:registersecurityinfo"]
    }

    locations {
      included_locations = ["All"]
      excluded_locations = [azuread_named_location.trusted[0].id]
    }

    users {
      included_users  = ["All"]
      excluded_groups = [local.break_glass]
    }
  }

  grant_controls {
    operator          = "OR"
    built_in_controls = ["block"]
  }
}

# CA008 Medium or high sign-in risk needs MFA. Needs Entra ID P2.
resource "azuread_conditional_access_policy" "ca008_signin_risk" {
  count        = var.enable_risk_policies ? 1 : 0
  display_name = "CA008 Sign-in risk medium and above requires MFA"
  state        = lookup(var.state_overrides, "CA008", var.policy_state)

  conditions {
    client_app_types    = ["all"]
    sign_in_risk_levels = ["medium", "high"]

    applications {
      included_applications = ["All"]
    }

    users {
      included_users  = ["All"]
      excluded_groups = [local.break_glass]
    }
  }

  grant_controls {
    operator          = "OR"
    built_in_controls = ["mfa"]
  }
}

# CA009 High user risk needs MFA and a password change. Needs Entra ID P2.
resource "azuread_conditional_access_policy" "ca009_user_risk" {
  count        = var.enable_risk_policies ? 1 : 0
  display_name = "CA009 High user risk requires a password change"
  state        = lookup(var.state_overrides, "CA009", var.policy_state)

  conditions {
    client_app_types = ["all"]
    user_risk_levels = ["high"]

    applications {
      included_applications = ["All"]
    }

    users {
      included_users  = ["All"]
      excluded_groups = [local.break_glass]
    }
  }

  grant_controls {
    operator          = "AND"
    built_in_controls = ["mfa", "passwordChange"]
  }
}
