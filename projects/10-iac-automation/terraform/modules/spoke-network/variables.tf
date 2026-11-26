variable "name" {
  description = "Spoke name, used as a prefix for every resource."
  type        = string
}

variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "address_space" {
  description = "Spoke address space, for example [\"10.50.0.0/22\"]."
  type        = list(string)
}

variable "subnets" {
  description = "Map of subnet name to CIDR. Every subnet gets its own NSG."
  type        = map(string)
}

variable "hub_vnet_id" {
  description = "Resource ID of the hub VNet to peer with. Empty string skips peering."
  type        = string
  default     = ""
}

variable "tags" {
  type    = map(string)
  default = {}
}
