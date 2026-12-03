variable "name_prefix" {
  description = "Prefix for group and application names."
  type        = string
  default     = "ZT"
}

variable "policy_state" {
  description = "State for every Conditional Access policy. Report-only is the safe default. Change it one policy at a time with state_overrides once the report-only review is clean."
  type        = string
  default     = "enabledForReportingButNotEnforced"

  validation {
    condition     = contains(["enabledForReportingButNotEnforced", "enabled", "disabled"], var.policy_state)
    error_message = "policy_state must be enabledForReportingButNotEnforced, enabled or disabled."
  }
}

variable "state_overrides" {
  description = "Per policy state, keyed by policy number, for example { CA001 = \"enabled\" }."
  type        = map(string)
  default     = {}

  validation {
    condition     = alltrue([for s in values(var.state_overrides) : contains(["enabledForReportingButNotEnforced", "enabled", "disabled"], s)])
    error_message = "Each override must be enabledForReportingButNotEnforced, enabled or disabled."
  }
}

variable "admin_role_ids" {
  description = "Directory role template IDs the admin policy covers. Defaults are well known built-in roles, check them in your tenant."
  type        = list(string)
  default = [
    "62e90394-69f5-4237-9190-012177145e10", # Global Administrator
    "e8611ab8-c189-46e8-94e1-60213ab1f814", # Privileged Role Administrator
    "194ae4cb-b126-40b2-bd5b-6091b380977d", # Security Administrator
    "b1be1c3e-b65d-4f19-8427-f6fa0d97feb9", # Conditional Access Administrator
    "29232cdf-9323-42fd-ade2-1d097af3e4de", # Exchange Administrator
    "f28a1f50-f6e7-4571-818b-6a12f2af6b6c", # SharePoint Administrator
  ]
}

variable "mfa_strength_id" {
  description = "Built-in authentication strength: Multifactor authentication."
  type        = string
  default     = "00000000-0000-0000-0000-000000000002"
}

variable "phishing_resistant_strength_id" {
  description = "Built-in authentication strength: Phishing-resistant MFA."
  type        = string
  default     = "00000000-0000-0000-0000-000000000004"
}

variable "sensitive_apps" {
  description = "Applications covered by the unmanaged device policy. Office365 is the built-in app group."
  type        = list(string)
  default     = ["Office365"]
}

variable "trusted_ip_ranges" {
  description = "Office or VPN egress ranges in CIDR form. Leave empty to skip the trusted location and the registration policy. 192.0.2.0/24 is a documentation range."
  type        = list(string)
  default     = []
}

variable "enable_risk_policies" {
  description = "Create the sign-in risk and user risk policies. They need Microsoft Entra ID P2."
  type        = bool
  default     = false
}

variable "github_repo" {
  description = "Optional owner/repo to trust for a secretless GitHub Actions identity. Leave empty to skip."
  type        = string
  default     = ""
}
