variable "subscription_id" {
  type = string
}

variable "location" {
  type    = string
  default = "westeurope"
}

variable "prefix" {
  type    = string
  default = "contoso-hub"
}

variable "hub_address_prefix" {
  type    = string
  default = "10.10.0.0/20"
}

variable "gateway_subnet_prefix" {
  type    = string
  default = "10.10.0.0/27"
}

variable "firewall_subnet_prefix" {
  type    = string
  default = "10.10.1.0/26"
}

variable "service_provider_name" {
  description = "Connectivity provider exactly as listed by az network express-route list-service-providers."
  type        = string
  default     = "Example Provider"
}

variable "peering_location" {
  type    = string
  default = "Example Location"
}

variable "bandwidth_in_mbps" {
  type    = number
  default = 1000
}

variable "configure_private_peering" {
  description = "Set false when the provider configures private peering for you."
  type        = bool
  default     = true
}

variable "peer_asn" {
  type    = number
  default = 65010
}

variable "primary_peer_prefix" {
  type    = string
  default = "198.51.100.0/30"
}

variable "secondary_peer_prefix" {
  type    = string
  default = "198.51.100.4/30"
}

variable "vlan_id" {
  type    = number
  default = 100
}

variable "peering_shared_key" {
  description = "BGP MD5 key for private peering, up to 25 letters and digits. Must match the AZURE neighbor password on the router. Pass with TF_VAR_peering_shared_key, never in a file. Null means no MD5, then remove the password line on the router too."
  type        = string
  sensitive   = true
  default     = null
}

variable "deploy_connection" {
  description = "Connect the gateway to the circuit. Leave false until the provider reports the circuit as Provisioned."
  type        = bool
  default     = false
}

variable "log_analytics_workspace_id" {
  description = "Workspace for circuit and gateway diagnostics. Empty string skips them."
  type        = string
  default     = ""
}

variable "tags" {
  description = "Tags for every resource. The policy gate in project 11 blocks a plan without owner, environment and cost_centre."
  type        = map(string)
  default = {
    customer    = "contoso"
    environment = "prod"
    owner       = "platform@contoso.example"
    cost_centre = "CC-1001"
    application = "hybrid-connectivity"
  }
}
