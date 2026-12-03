output "group_ids" {
  description = "Object IDs of the persona groups. Put the break-glass ID in config/baseline.json."
  value = {
    employees      = azuread_group.employees.object_id
    contractors    = azuread_group.contractors.object_id
    admin_accounts = azuread_group.admin_accounts.object_id
    break_glass    = azuread_group.break_glass.object_id
    exceptions     = azuread_group.exceptions.object_id
  }
}

output "policy_states" {
  description = "State of each policy created."
  value = merge(
    {
      ca001 = azuread_conditional_access_policy.ca001_block_legacy.state
      ca002 = azuread_conditional_access_policy.ca002_admins.state
      ca003 = azuread_conditional_access_policy.ca003_employees_mfa.state
      ca004 = azuread_conditional_access_policy.ca004_guests_mfa.state
      ca005 = azuread_conditional_access_policy.ca005_limit_unmanaged.state
      ca006 = azuread_conditional_access_policy.ca006_native_apps.state
    },
    { for p in azuread_conditional_access_policy.ca007_register_security_info : "ca007" => p.state },
    { for p in azuread_conditional_access_policy.ca008_signin_risk : "ca008" => p.state },
    { for p in azuread_conditional_access_policy.ca009_user_risk : "ca009" => p.state },
  )
}

output "pipeline_client_id" {
  description = "Client ID of the secretless pipeline identity, empty when github_repo is not set."
  value       = try(azuread_application.pipeline[0].client_id, "")
}
