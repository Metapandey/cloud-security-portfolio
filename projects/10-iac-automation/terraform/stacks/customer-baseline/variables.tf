variable "subscription_id" {
  type = string
}

variable "customer_code" {
  description = "Short lowercase code, 3 to 8 letters, used in every name."
  type        = string

  validation {
    condition     = can(regex("^[a-z]{3,8}$", var.customer_code))
    error_message = "customer_code must be 3 to 8 lowercase letters."
  }
}

variable "environment" {
  type = string

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test or prod."
  }
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "address_space" {
  type = list(string)
}

variable "subnets" {
  type = map(string)
}

variable "hub_vnet_id" {
  type    = string
  default = ""
}

variable "log_analytics_workspace_id" {
  type    = string
  default = ""
}

variable "owner" {
  description = "Team or person accountable for the resources. Goes into the owner tag."
  type        = string
}

variable "cost_centre" {
  type = string
}
