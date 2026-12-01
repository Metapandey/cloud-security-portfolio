# External HTTPS load balancer in front of Cloud Run, with Cloud Armor attached.
# Created only when lb_domain is set, because the managed certificate needs a real domain.
resource "google_compute_region_network_endpoint_group" "app" {
  count = local.lb_enabled ? 1 : 0

  name                  = "${var.name_prefix}-app-neg"
  region                = var.region
  network_endpoint_type = "SERVERLESS"

  cloud_run {
    service = google_cloud_run_v2_service.app[0].name
  }
}

resource "google_compute_backend_service" "app" {
  count = local.lb_enabled ? 1 : 0

  name                  = "${var.name_prefix}-app-backend"
  load_balancing_scheme = "EXTERNAL_MANAGED"
  security_policy       = google_compute_security_policy.edge.id

  backend {
    group = google_compute_region_network_endpoint_group.app[0].id
  }

  log_config {
    enable      = true
    sample_rate = 1.0
  }
}

resource "google_compute_url_map" "app" {
  count = local.lb_enabled ? 1 : 0

  name            = "${var.name_prefix}-app-urlmap"
  default_service = google_compute_backend_service.app[0].id
}

resource "google_compute_managed_ssl_certificate" "app" {
  count = local.lb_enabled ? 1 : 0

  name = "${var.name_prefix}-app-cert"

  managed {
    domains = [var.lb_domain]
  }
}

resource "google_compute_ssl_policy" "modern" {
  count = local.lb_enabled ? 1 : 0

  name            = "${var.name_prefix}-tls12-restricted"
  profile         = "RESTRICTED"
  min_tls_version = "TLS_1_2"
}

resource "google_compute_target_https_proxy" "app" {
  count = local.lb_enabled ? 1 : 0

  name             = "${var.name_prefix}-app-proxy"
  url_map          = google_compute_url_map.app[0].id
  ssl_certificates = [google_compute_managed_ssl_certificate.app[0].id]
  ssl_policy       = google_compute_ssl_policy.modern[0].id
}

resource "google_compute_global_address" "app" {
  count = local.lb_enabled ? 1 : 0

  name = "${var.name_prefix}-app-ip"
}

resource "google_compute_global_forwarding_rule" "app" {
  count = local.lb_enabled ? 1 : 0

  name                  = "${var.name_prefix}-app-https"
  load_balancing_scheme = "EXTERNAL_MANAGED"
  port_range            = "443"
  target                = google_compute_target_https_proxy.app[0].id
  ip_address            = google_compute_global_address.app[0].id
}
