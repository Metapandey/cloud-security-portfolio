variable "aws_region" {
  type    = string
  default = "eu-west-1"
}

variable "environment" {
  type    = string
  default = "lab"
}

variable "vpc_cidr" {
  description = "Workload VPC range. Must not overlap Azure, Google Cloud or on-premises."
  type        = string
  default     = "10.20.0.0/16"
}

variable "private_subnet_cidrs" {
  type    = list(string)
  default = ["10.20.1.0/24", "10.20.2.0/24"]
}

variable "azs" {
  type    = list(string)
  default = ["eu-west-1a", "eu-west-1b"]
}

variable "tgw_asn" {
  description = "Amazon side ASN of the transit gateway."
  type        = number
  default     = 64512
}

variable "dx_gateway_asn" {
  description = "Amazon side ASN of the Direct Connect gateway. Must differ from the transit gateway ASN."
  type        = number
  default     = 64513
}

variable "remote_prefixes" {
  description = "Prefixes learned from Azure, Google Cloud and on-premises that the VPC should route to."
  type        = list(string)
  default     = ["10.0.0.0/16", "10.10.0.0/20", "10.10.16.0/20", "10.30.0.0/16"]
}

variable "dx_allowed_prefixes" {
  description = "Prefixes the Direct Connect gateway advertises to the on-premises router. Summarise where possible."
  type        = list(string)
  default     = ["10.20.0.0/16"]
}

variable "dx_connection_id" {
  description = "ID of the Direct Connect connection or hosted connection. Leave empty to skip the virtual interface."
  type        = string
  default     = ""
}

variable "vif_vlan" {
  type    = number
  default = 200
}

variable "vif_customer_asn" {
  type    = number
  default = 65010
}

variable "vif_amazon_address" {
  type    = string
  default = "198.51.100.9/30"
}

variable "vif_customer_address" {
  type    = string
  default = "198.51.100.10/30"
}

variable "vif_bgp_auth_key" {
  description = "BGP MD5 key. Pass through an environment variable or a secret store, never commit it."
  type        = string
  default     = ""
  sensitive   = true
}
