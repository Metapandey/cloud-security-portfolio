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

variable "tags" {
  description = "Tags for every resource. The policy gate in project 11 blocks a plan without owner, environment and cost_centre."
  type        = map(string)
  default = {
    customer    = "contoso"
    environment = "prod"
    owner       = "platform@contoso.example"
    cost_centre = "CC-1001"
    application = "slo-alerts"
  }
}
