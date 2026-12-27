locals {
  # Google documented private and restricted API virtual IPs. Restricted is the
  # one that works with VPC Service Controls, so it is used once a perimeter exists.
  api_vip_name  = var.access_policy_id != "" ? "restricted.googleapis.com." : "private.googleapis.com."
  api_vip_range = var.access_policy_id != "" ? "199.36.153.4/30" : "199.36.153.8/30"
  api_vip_addrs = var.access_policy_id != "" ? ["199.36.153.4", "199.36.153.5", "199.36.153.6", "199.36.153.7"] : ["199.36.153.8", "199.36.153.9", "199.36.153.10", "199.36.153.11"]
  tier_sas      = [google_service_account.web.email, google_service_account.app.email, google_service_account.data.email]
}

resource "google_compute_network" "main" {
  name                    = "${var.name_prefix}-vpc"
  auto_create_subnetworks = false
  routing_mode            = "REGIONAL"
  depends_on              = [google_project_service.apis]
}

resource "google_compute_subnetwork" "tier" {
  for_each = var.subnets

  name                     = "${var.name_prefix}-${each.key}"
  ip_cidr_range            = each.value.cidr
  region                   = var.region
  network                  = google_compute_network.main.id
  private_ip_google_access = true

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = var.flow_log_sampling
    metadata             = "INCLUDE_ALL_METADATA"
  }

  lifecycle {
    # GKE adds its own secondary ranges to the subnet.
    ignore_changes = [secondary_ip_range]
  }
}

# Send Google API calls to a private virtual IP so workloads need no internet path.
resource "google_dns_managed_zone" "googleapis" {
  name        = "${var.name_prefix}-googleapis"
  dns_name    = "googleapis.com."
  description = "Route Google API calls to the private or restricted virtual IP"
  visibility  = "private"

  private_visibility_config {
    networks {
      network_url = google_compute_network.main.id
    }
  }
}

resource "google_dns_record_set" "api_vip" {
  managed_zone = google_dns_managed_zone.googleapis.name
  name         = local.api_vip_name
  type         = "A"
  ttl          = 300
  rrdatas      = local.api_vip_addrs
}

resource "google_dns_record_set" "api_wildcard" {
  managed_zone = google_dns_managed_zone.googleapis.name
  name         = "*.googleapis.com."
  type         = "CNAME"
  ttl          = 300
  rrdatas      = [local.api_vip_name]
}

# Ingress: deny by default, then allow only what each tier needs.
resource "google_compute_firewall" "deny_all_ingress" {
  name          = "${var.name_prefix}-deny-all-ingress"
  network       = google_compute_network.main.name
  direction     = "INGRESS"
  priority      = 65000
  source_ranges = ["0.0.0.0/0"]

  deny {
    protocol = "all"
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

# 35.235.240.0/20 is the range Google documents for IAP TCP forwarding.
resource "google_compute_firewall" "allow_iap_ssh" {
  name                    = "${var.name_prefix}-allow-iap-ssh"
  network                 = google_compute_network.main.name
  direction               = "INGRESS"
  priority                = 1000
  source_ranges           = ["35.235.240.0/20"]
  target_service_accounts = local.tier_sas

  allow {
    protocol = "tcp"
    ports    = ["22"]
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

# HTTPS health checks from the documented load balancer probe networks.
resource "google_compute_firewall" "allow_health_checks" {
  name                    = "${var.name_prefix}-allow-health-checks"
  network                 = google_compute_network.main.name
  direction               = "INGRESS"
  priority                = 1000
  source_ranges           = ["130.211.0.0/22", "35.191.0.0/16"]
  target_service_accounts = [google_service_account.web.email]

  allow {
    protocol = "tcp"
    ports    = ["443"]
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_firewall" "allow_web_to_app" {
  name                    = "${var.name_prefix}-allow-web-to-app"
  network                 = google_compute_network.main.name
  direction               = "INGRESS"
  priority                = 1000
  source_service_accounts = [google_service_account.web.email]
  target_service_accounts = [google_service_account.app.email]

  allow {
    protocol = "tcp"
    ports    = ["8080"]
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_firewall" "allow_app_to_data" {
  name                    = "${var.name_prefix}-allow-app-to-data"
  network                 = google_compute_network.main.name
  direction               = "INGRESS"
  priority                = 1000
  source_service_accounts = [google_service_account.app.email]
  target_service_accounts = [google_service_account.data.email]

  allow {
    protocol = "tcp"
    ports    = ["5432"]
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

# Egress: deny the internet, allow Google APIs and the VPC itself.
resource "google_compute_firewall" "deny_all_egress" {
  name               = "${var.name_prefix}-deny-all-egress"
  network            = google_compute_network.main.name
  direction          = "EGRESS"
  priority           = 65000
  destination_ranges = ["0.0.0.0/0"]

  deny {
    protocol = "all"
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_firewall" "allow_egress_google_apis" {
  name               = "${var.name_prefix}-allow-egress-google-apis"
  network            = google_compute_network.main.name
  direction          = "EGRESS"
  priority           = 1000
  destination_ranges = [local.api_vip_range]

  allow {
    protocol = "tcp"
    ports    = ["443"]
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}

resource "google_compute_firewall" "allow_egress_vpc" {
  name               = "${var.name_prefix}-allow-egress-vpc"
  network            = google_compute_network.main.name
  direction          = "EGRESS"
  priority           = 1000
  destination_ranges = [for s in var.subnets : s.cidr]

  allow {
    protocol = "tcp"
    ports    = ["8080", "5432"]
  }

  log_config {
    metadata = "INCLUDE_ALL_METADATA"
  }
}
