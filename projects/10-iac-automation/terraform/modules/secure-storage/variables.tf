variable "name" {
  description = "Storage account name: 3 to 24 lowercase letters and digits, globally unique."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.name))
    error_message = "Storage account names must be 3 to 24 lowercase letters or digits."
  }
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "replication_type" {
  type    = string
  default = "ZRS"
}

variable "allowed_subnet_ids" {
  description = "Subnets allowed through the storage firewall (service endpoint). Use private endpoints in production."
  type        = list(string)
  default     = []
}

variable "public_network_access" {
  description = "Set false for production, where the account is reached through a private endpoint. True by default so a lab plan works end to end."
  type        = bool
  default     = true
}

variable "log_analytics_workspace_id" {
  description = "Workspace for diagnostics. Empty string skips diagnostics."
  type        = string
  default     = ""
}

variable "tags" {
  type    = map(string)
  default = {}
}
