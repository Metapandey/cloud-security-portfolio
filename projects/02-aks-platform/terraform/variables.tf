variable "subscription_id" {
  description = "Subscription that will hold the spoke."
  type        = string
}

variable "name_prefix" {
  description = "Short prefix used in resource names, for example contoso-aks-dev."
  type        = string
}

variable "location" {
  description = "Azure region."
  type        = string
  default     = "westeurope"
}

variable "environment" {
  description = "Environment tag and name suffix: dev, test or prod. Use one copy of this stack per environment."
  type        = string

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test or prod."
  }
}

variable "kubernetes_version" {
  description = "Minor version of Kubernetes, for example 1.30. Leave null to use the region default."
  type        = string
  default     = null
}

variable "spoke_address_space" {
  description = "Address space of the spoke virtual network."
  type        = string
  default     = "10.20.0.0/16"
}

variable "aks_subnet_prefix" {
  description = "Subnet for AKS nodes. Azure CNI gives each pod a VNet IP, so size it for nodes times max pods."
  type        = string
  default     = "10.20.0.0/22"
}

variable "service_cidr" {
  description = "Kubernetes service CIDR. Must not overlap the spoke, the hub or on-premises ranges."
  type        = string
  default     = "172.16.0.0/16"
}

variable "dns_service_ip" {
  description = "DNS service IP inside service_cidr."
  type        = string
  default     = "172.16.0.10"
}

variable "firewall_private_ip" {
  description = "Private IP of the hub firewall that inspects all egress. Used as the next hop of the default route."
  type        = string
}

variable "hub_vnet_id" {
  description = "Resource ID of the hub virtual network. Leave empty to skip the spoke to hub peering."
  type        = string
  default     = ""
}

variable "admin_group_object_ids" {
  description = "Entra group object IDs that get cluster admin rights. Local accounts are disabled."
  type        = list(string)
}

variable "system_node_vm_size" {
  type    = string
  default = "Standard_D4ds_v5"
}

variable "user_node_vm_size" {
  type    = string
  default = "Standard_D8ds_v5"
}

variable "system_node_min" {
  type    = number
  default = 3
}

variable "system_node_max" {
  type    = number
  default = 5
}

variable "user_node_min" {
  type    = number
  default = 2
}

variable "user_node_max" {
  type    = number
  default = 10
}

variable "acr_public_network_access_enabled" {
  description = "Leave true until a private endpoint for the registry exists, then set to false."
  type        = bool
  default     = true
}

variable "tags" {
  description = "Tags for every resource. The policy gate in project 11 blocks a plan without owner, environment and cost_centre."
  type        = map(string)
  default = {
    customer    = "contoso"
    owner       = "platform@contoso.example"
    cost_centre = "CC-1001"
    application = "aks-platform"
  }
}
