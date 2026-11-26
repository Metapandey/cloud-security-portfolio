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
  description = "Entra ID group allowed to use the desktop."
  type        = string
  default     = "00000000-0000-0000-0000-000000000000"
}

variable "private_endpoint_subnet_id" {
  description = "Subnet for the storage private endpoint. Empty for a lab, which keeps the public endpoint."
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
  type = map(string)
  default = {
    costCenter = "end-user-computing"
    workload   = "avd"
  }
}
