# Google Cloud leg: VPC, Cloud Router and a Partner Interconnect VLAN attachment.
# Not validated or applied in the environment that built it.

terraform {
  required_version = ">= 1.6.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

variable "project_id" {
  type    = string
  default = "contoso-network-lab"
}

variable "region" {
  type    = string
  default = "europe-west1"
}

variable "subnet_cidr" {
  description = "Workload range. Must not overlap Azure, AWS or on-premises."
  type        = string
  default     = "10.30.0.0/16"
}

variable "router_asn" {
  description = "Cloud Router ASN. Google requires 16550 for Partner Interconnect."
  type        = number
  default     = 16550
}

variable "remote_prefixes" {
  description = "Prefixes of Azure, AWS and on-premises that should be reachable from Google Cloud."
  type        = map(string)
  default = {
    onprem = "10.0.0.0/16"
    azure  = "10.10.0.0/20"
    aws    = "10.20.0.0/16"
  }
}

variable "edge_availability_domain" {
  description = "AVAILABILITY_DOMAIN_1 or AVAILABILITY_DOMAIN_2. Use one of each for a redundant pair."
  type        = string
  default     = "AVAILABILITY_DOMAIN_1"
}

resource "google_compute_network" "hybrid" {
  name                    = "hybrid-vpc"
  auto_create_subnetworks = false
  routing_mode            = "GLOBAL"
}

resource "google_compute_subnetwork" "workload" {
  name                     = "workload"
  ip_cidr_range            = var.subnet_cidr
  network                  = google_compute_network.hybrid.id
  region                   = var.region
  private_ip_google_access = true

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 0.5
    metadata             = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_router" "interconnect" {
  name    = "hybrid-router"
  network = google_compute_network.hybrid.id
  region  = var.region

  bgp {
    asn               = var.router_asn
    advertise_mode    = "CUSTOM"
    advertised_groups = []

    advertised_ip_ranges {
      range       = var.subnet_cidr
      description = "Workload subnet"
    }
  }
}

resource "google_compute_interconnect_attachment" "partner" {
  name                     = "hybrid-attachment-1"
  type                     = "PARTNER"
  router                   = google_compute_router.interconnect.id
  region                   = var.region
  edge_availability_domain = var.edge_availability_domain
  admin_enabled            = false
  mtu                      = "1440"
}

# Allow only the ranges you expect from the remote sides.
resource "google_compute_firewall" "allow_remote" {
  name      = "allow-hybrid-ingress"
  network   = google_compute_network.hybrid.name
  direction = "INGRESS"
  priority  = 1000

  source_ranges = values(var.remote_prefixes)

  allow {
    protocol = "tcp"
    ports    = ["22", "443"]
  }

  allow {
    protocol = "icmp"
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

output "pairing_key" {
  description = "Give this key to the connectivity partner so it can finish the attachment."
  value       = google_compute_interconnect_attachment.partner.pairing_key
}
