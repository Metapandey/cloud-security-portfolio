variable "aws_region" {
  description = "Region for the DR site. Pick one in the same geography as the primary for data residency."
  type        = string
  default     = "eu-west-1"
}

variable "name_prefix" {
  description = "Short prefix for resource names, for example contoso-dr."
  type        = string
}

variable "environment" {
  description = "dev, test or prod."
  type        = string

  validation {
    condition     = contains(["dev", "test", "prod"], var.environment)
    error_message = "environment must be dev, test or prod."
  }
}

# ---------------------------------------------------------------- Network

variable "vpc_cidr" {
  description = "CIDR of the DR VPC. Must not overlap the Azure or on-premises ranges."
  type        = string
  default     = "10.50.0.0/16"
}

variable "private_subnet_cidrs" {
  description = "Two private subnets, one per availability zone, for app servers and the database."
  type        = list(string)
  default     = ["10.50.1.0/24", "10.50.2.0/24"]
}

variable "ingress_subnet_cidrs" {
  description = "Two private ingress subnets, one per availability zone, for the load balancer."
  type        = list(string)
  default     = ["10.50.101.0/24", "10.50.102.0/24"]
}

variable "primary_site_cidr" {
  description = "Address range of the primary Azure environment, reached over the VPN."
  type        = string
  default     = "10.10.0.0/16"
}

variable "primary_vpn_public_ip" {
  description = "Public IP of the Azure VPN gateway that terminates the tunnel."
  type        = string
}

# ---------------------------------------------------------------- Application tier

variable "app_ami_id" {
  description = "AMI of the application server, built from the same pipeline as the primary."
  type        = string
}

variable "app_instance_type" {
  type    = string
  default = "t3.medium"
}

variable "app_port" {
  type    = number
  default = 8080
}

variable "app_max_instances" {
  description = "Upper limit for the auto scaling group during a failover."
  type        = number
  default     = 4
}

variable "health_check_path" {
  description = "Path the load balancer and the DNS health check call."
  type        = string
  default     = "/healthz"
}

# ---------------------------------------------------------------- Database

variable "db_instance_class" {
  type    = string
  default = "db.t3.medium"
}

variable "db_allocated_storage" {
  type    = number
  default = 50
}

# ---------------------------------------------------------------- DNS and TLS

variable "private_zone_name" {
  description = "Domain name of the existing private failover zone."
  type        = string
}

variable "route53_zone_id" {
  description = "Existing private Route 53 zone resolvable by the recovery clients."
  type        = string
}

variable "record_name" {
  description = "Fully qualified name users connect to, for example app.example.com."
  type        = string
}

variable "primary_public_ip" {
  description = "Public IP of the primary site that serves record_name during normal operation."
  type        = string
}

variable "acm_certificate_arn" {
  description = "ACM certificate in the DR region that covers record_name."
  type        = string
}

variable "approved_https_sources" {
  description = "Approved IPv4 client networks for the recovery load balancer. No inbound clients by default."
  type        = set(string)
  default     = []
  validation {
    condition = alltrue([for prefix in var.approved_https_sources :
      can(cidrnetmask(prefix)) &&
      can(regex("^(10[.]|192[.]168[.]|172[.](1[6-9]|2[0-9]|3[01])[.])", prefix)) &&
      try(tonumber(split("/", prefix)[1]) >= 16 && cidrhost(prefix, 0) == split("/", prefix)[0], false)
    ])
    error_message = "Provide canonical RFC 1918 IPv4 sources with a prefix length of 16 or greater."
  }
}
