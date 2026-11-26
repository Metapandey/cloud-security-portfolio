variable "subscription_id" {
  type = string
}

variable "prefix" {
  type    = string
  default = "contoso"
}

variable "source_location" {
  description = "Region the workloads run in today."
  type        = string
  default     = "westeurope"
}

variable "target_location" {
  description = "Recovery region. The vault lives here."
  type        = string
  default     = "northeurope"
}

variable "log_analytics_workspace_id" {
  description = "Workspace for Site Recovery logs. Empty string skips diagnostics."
  type        = string
  default     = ""
}

variable "recovery_point_retention_minutes" {
  type    = number
  default = 1440
}

variable "app_consistent_frequency_minutes" {
  type    = number
  default = 60
}

variable "source_network_id" {
  description = "VNet in the source region. Empty string skips network mapping."
  type        = string
  default     = ""
}

variable "target_network_id" {
  description = "VNet in the recovery region that failed over VMs join."
  type        = string
  default     = ""
}

variable "replicated_vms" {
  description = "VMs to protect. Leave empty to build only the vault, policy and mappings first (wave zero)."
  type = map(object({
    vm_id              = string
    os_disk_id         = string
    os_disk_type       = string
    nic_id             = string
    target_subnet_name = string
  }))
  default = {}
}

variable "tags" {
  type = map(string)
  default = {
    costCenter = "platform"
    workload   = "migration-and-dr"
  }
}
