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
  description = "Backup tiers. Keep in step with config/retention-tiers.json. frequency_hours is 24 for a daily policy, or 4, 6, 8 or 12 for an Enhanced (V2) policy that runs around the clock from run_time."
  type = map(object({
    run_time           = string
    frequency_hours    = number
    daily_days         = number
    weekly_weeks       = number
    monthly_months     = number
    instant_restore_ds = number
  }))
  default = {
    gold   = { run_time = "02:00", frequency_hours = 4, daily_days = 30, weekly_weeks = 12, monthly_months = 12, instant_restore_ds = 5 }
    silver = { run_time = "23:00", frequency_hours = 24, daily_days = 14, weekly_weeks = 8, monthly_months = 6, instant_restore_ds = 2 }
    bronze = { run_time = "23:30", frequency_hours = 24, daily_days = 7, weekly_weeks = 4, monthly_months = 0, instant_restore_ds = 2 }
  }

  validation {
    condition     = alltrue([for t in values(var.tiers) : contains([4, 6, 8, 12, 24], t.frequency_hours)])
    error_message = "frequency_hours must be 4, 6, 8, 12 or 24."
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
  description = "Tags for every resource. The policy gate in project 11 blocks a plan without owner, environment and cost_centre."
  type        = map(string)
  default = {
    customer    = "contoso"
    environment = "prod"
    owner       = "platform@contoso.example"
    cost_centre = "CC-1001"
    application = "backup"
  }
}
