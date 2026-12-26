variable "platform_subscription_id" {
  description = "Subscription that holds the hub network, logging and Key Vault."
  type        = string
}

variable "prefix" {
  description = "Short lowercase name used in every resource and management group ID."
  type        = string
  default     = "contoso"

  validation {
    condition     = can(regex("^[a-z0-9]{3,8}$", var.prefix))
    error_message = "prefix must be 3 to 8 lowercase letters or digits."
  }
}

variable "root_display_name" {
  type    = string
  default = "Contoso"
}

variable "deploy_management_groups" {
  description = "Create the management group tree and assign the policy baseline. Needs tenant level rights."
  type        = bool
  default     = true
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "allowed_locations" {
  type    = list(string)
  default = ["westeurope", "northeurope"]
}

variable "required_tag_name" {
  type    = string
  default = "cost_centre"
}

variable "policy_enforce" {
  description = "false = report only (DoNotEnforce). Start with false, review compliance, then enforce."
  type        = bool
  default     = false
}

variable "regulatory_initiative_ids" {
  description = "Built-in regulatory initiative IDs to assign for reporting only, for example ISO 27001 or HIPAA HITRUST."
  type        = list(string)
  default     = []
}

variable "hub_address_space" {
  type    = string
  default = "10.0.0.0/22"
}

variable "spoke_address_space" {
  type    = string
  default = "10.1.0.0/22"
}

variable "deploy_firewall" {
  description = "Azure Firewall in the hub with a default route from the spoke. Costs money, off by default."
  type        = bool
  default     = false
}

variable "allowed_egress_fqdns" {
  description = "Public host names the spokes may reach through the firewall on ports 80 and 443. Everything not listed is blocked."
  type        = list(string)
  default     = ["packages.microsoft.com", "azure.archive.ubuntu.com", "archive.ubuntu.com", "security.ubuntu.com"]
}

variable "defender_plans" {
  type    = list(string)
  default = ["VirtualMachines", "StorageAccounts", "KeyVaults", "Arm"]
}

variable "log_retention_days" {
  type    = number
  default = 90
}

variable "tags" {
  description = "Tags for every resource. The policy gate in project 11 blocks a plan without owner, environment and cost_centre."
  type        = map(string)
  default = {
    customer    = "contoso"
    environment = "prod"
    owner       = "platform@contoso.example"
    cost_centre = "CC-1001"
    application = "landing-zone"
  }
}
