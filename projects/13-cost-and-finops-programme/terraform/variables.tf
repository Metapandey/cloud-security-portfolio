variable "subscription_id" {
  description = "Subscription that gets the budget and the tag policy."
  type        = string
}

variable "monthly_budget" {
  description = "Monthly budget for the subscription, in the billing currency."
  type        = number
  default     = 5000
}

variable "budget_start_date" {
  description = "First day of a month, RFC 3339, for example 2026-12-01T00:00:00Z."
  type        = string
  default     = "2026-12-01T00:00:00Z"
}

variable "contact_emails" {
  description = "Mailbox that receives budget alerts. Use a shared mailbox."
  type        = list(string)
  default     = ["finops@contoso.example"]
}

variable "actual_thresholds" {
  description = "Percentages of the budget that raise an alert on actual spend."
  type        = list(number)
  default     = [50, 80, 100]
}

variable "forecast_thresholds" {
  description = "Percentages of the budget that raise an alert on forecast spend."
  type        = list(number)
  default     = [100, 110]
}

variable "resource_group_budgets" {
  description = "Optional budgets per existing resource group, as name to monthly amount. Empty by default so a lab deploy does not need any group."
  type        = map(number)
  default     = {}
}

variable "required_tags" {
  type    = list(string)
  default = ["customer", "environment", "owner", "cost_centre", "application"]
}

variable "tag_policy_effect" {
  description = "Audit first, then Deny once the backlog from tag_compliance.py is cleared. Disabled turns the policy off."
  type        = string
  default     = "Audit"

  validation {
    condition     = contains(["Audit", "Deny", "Disabled"], var.tag_policy_effect)
    error_message = "tag_policy_effect must be Audit, Deny or Disabled."
  }
}
