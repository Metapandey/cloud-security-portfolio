variable "subscription_id" {
  type = string
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "prefix" {
  type    = string
  default = "contoso-avd"
}

variable "max_sessions_per_host" {
  description = "Take it from scripts/size-host-pool.py."
  type        = number
  default     = 32
}

variable "profile_share_gib" {
  type    = number
  default = 1500
}

variable "user_group_object_id" {
  description = "Entra ID group allowed to use the desktop. It also gets read and write access to the profile share."
  type        = string
  default     = "00000000-0000-0000-0000-000000000000"
}

variable "private_endpoint_subnet_id" {
  description = "Subnet for the storage private endpoint. Leave empty for offline validation only. Public access stays disabled."
  type        = string
  default     = ""
}

variable "file_private_dns_zone_id" {
  type    = string
  default = ""
}

variable "log_analytics_workspace_id" {
  type    = string
  default = ""
}

variable "scaling_time_zone" {
  type    = string
  default = "GMT Standard Time"
}

variable "tags" {
  description = "Tags for every resource. The policy gate in project 11 blocks a plan without owner, environment and cost_centre."
  type        = map(string)
  default = {
    customer    = "contoso"
    environment = "dev"
    owner       = "platform@contoso.example"
    cost_centre = "CC-1001"
    application = "avd"
  }
}
