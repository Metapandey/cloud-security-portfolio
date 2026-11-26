variable "subscription_id" {
  type = string
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "resource_group_name" {
  type    = string
  default = "rg-contoso-monitor"
}

variable "log_analytics_workspace_id" {
  description = "Workspace that holds the AppRequests table."
  type        = string
}

variable "paging_webhook_url" {
  description = "Webhook of the paging tool. Pass with TF_VAR_paging_webhook_url, never in a file."
  type        = string
  sensitive   = true
}

variable "ticket_email" {
  type    = string
  default = "payments-team@contoso.example"
}

variable "service" {
  type    = string
  default = "checkout"
}
