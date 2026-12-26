variable "subscription_id" {
  description = "Subscription that will hold the data platform."
  type        = string
}

variable "name_prefix" {
  description = "Short lowercase prefix, 3 to 10 characters, for example contoso."
  type        = string

  validation {
    condition     = can(regex("^[a-z0-9]{3,10}$", var.name_prefix))
    error_message = "name_prefix must be 3 to 10 lowercase letters or digits."
  }
}

variable "environment" {
  description = "dev, test or prod. Use one stack per environment."
  type        = string

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test or prod."
  }
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "virtual_network_id" {
  description = "Virtual network that hosts the private endpoints. Private DNS zones are linked to it."
  type        = string
}

variable "private_endpoint_subnet_id" {
  description = "Subnet for the private endpoints."
  type        = string
}

variable "data_engineer_group_id" {
  description = "Entra group object ID for engineers who read and write every zone."
  type        = string
}

variable "analyst_group_id" {
  description = "Entra group object ID for analysts who read the gold zone only."
  type        = string
}

variable "tags" {
  description = "Tags for every resource. The policy gate in project 11 blocks a plan without owner, environment and cost_centre."
  type        = map(string)
  default = {
    customer    = "contoso"
    owner       = "platform@contoso.example"
    cost_centre = "CC-1001"
    application = "lakehouse"
  }
}
