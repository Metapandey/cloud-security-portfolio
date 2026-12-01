locals {
  # Preconfigured WAF rule sets at the lowest sensitivity, to keep false positives down.
  waf_rules = {
    sqli = { priority = 1000, expression = "evaluatePreconfiguredWaf('sqli-v33-stable', {'sensitivity': 1})" }
    xss  = { priority = 1010, expression = "evaluatePreconfiguredWaf('xss-v33-stable', {'sensitivity': 1})" }
    lfi  = { priority = 1020, expression = "evaluatePreconfiguredWaf('lfi-v33-stable', {'sensitivity': 1})" }
    rce  = { priority = 1030, expression = "evaluatePreconfiguredWaf('rce-v33-stable', {'sensitivity': 1})" }
    scan = { priority = 1040, expression = "evaluatePreconfiguredWaf('scannerdetection-v33-stable', {'sensitivity': 1})" }
  }

  geo_expression = join(" || ", [for code in var.blocked_region_codes : "origin.region_code == '${code}'"])
}

resource "google_compute_security_policy" "edge" {
  name        = "${var.name_prefix}-edge-policy"
  description = "WAF rules, rate limit and adaptive protection for the public edge"

  dynamic "rule" {
    for_each = local.waf_rules

    content {
      action      = "deny(403)"
      priority    = rule.value.priority
      preview     = var.armor_preview
      description = "WAF ${rule.key}"

      match {
        expr {
          expression = rule.value.expression
        }
      }
    }
  }

  dynamic "rule" {
    for_each = length(var.blocked_region_codes) > 0 ? [1] : []

    content {
      action      = "deny(403)"
      priority    = 900
      preview     = var.armor_preview
      description = "Blocked regions"

      match {
        expr {
          expression = local.geo_expression
        }
      }
    }
  }

  rule {
    action      = "throttle"
    priority    = 2000
    preview     = var.armor_preview
    description = "Rate limit per client IP"

    match {
      versioned_expr = "SRC_IPS_V1"

      config {
        src_ip_ranges = ["*"]
      }
    }

    rate_limit_options {
      conform_action = "allow"
      exceed_action  = "deny(429)"
      enforce_on_key = "IP"

      rate_limit_threshold {
        count        = var.rate_limit_per_minute
        interval_sec = 60
      }
    }
  }

  rule {
    action      = "allow"
    priority    = 2147483647
    description = "Default rule"

    match {
      versioned_expr = "SRC_IPS_V1"

      config {
        src_ip_ranges = ["*"]
      }
    }
  }

  adaptive_protection_config {
    layer_7_ddos_defense_config {
      enable = true
    }
  }

  depends_on = [google_project_service.apis]
}
