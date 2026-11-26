variable "subscription_id" {
  type = string
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "vault_name" {
  type    = string
  default = "rsv-contoso-backup"
}

variable "storage_mode" {
  description = "GeoRedundant, LocallyRedundant or ZoneRedundant. Cannot change after the first item is protected."
  type        = string
  default     = "GeoRedundant"

  validation {
    condition     = contains(["GeoRedundant", "LocallyRedundant", "ZoneRedundant"], var.storage_mode)
    error_message = "storage_mode must be GeoRedundant, LocallyRedundant or ZoneRedundant."
  }
}

variable "log_analytics_workspace_id" {
  type    = string
  default = ""
}

variable "tiers" {
  description = "Backup tiers. Keep in step with config/retention-tiers.json."
  type = map(object({
    run_time           = string
    daily_days         = number
    weekly_weeks       = number
    monthly_months     = number
    instant_restore_ds = number
  }))
  default = {
    gold   = { run_time = "02:00", daily_days = 30, weekly_weeks = 12, monthly_months = 12, instant_restore_ds = 5 }
    silver = { run_time = "23:00", daily_days = 14, weekly_weeks = 8, monthly_months = 6, instant_restore_ds = 2 }
    bronze = { run_time = "23:30", daily_days = 7, weekly_weeks = 4, monthly_months = 0, instant_restore_ds = 2 }
  }
}

variable "protected_vms" {
  description = "VMs to protect: name => { vm_id, tier }. Tier must be a key of var.tiers."
  type = map(object({
    vm_id = string
    tier  = string
  }))
  default = {}
}

variable "tags" {
  type = map(string)
  default = {
    costCenter = "platform"
    workload   = "backup"
  }
}
