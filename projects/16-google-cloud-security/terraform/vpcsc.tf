# VPC Service Controls perimeter. It needs an organisation access policy, so it is
# created only when access_policy_id is set. It starts in dry run: violations are
# logged and nothing is blocked until vpcsc_enforce is true.
locals {
  perimeter_resources = ["projects/${data.google_project.this.number}"]
}

resource "google_access_context_manager_service_perimeter" "main" {
  count = var.access_policy_id != "" ? 1 : 0

  parent                    = "accessPolicies/${var.access_policy_id}"
  name                      = "accessPolicies/${var.access_policy_id}/servicePerimeters/${local.perimeter_name}"
  title                     = local.perimeter_name
  perimeter_type            = "PERIMETER_TYPE_REGULAR"
  use_explicit_dry_run_spec = true

  spec {
    resources           = local.perimeter_resources
    restricted_services = var.vpcsc_restricted_services

    vpc_accessible_services {
      enable_restriction = true
      allowed_services   = ["RESTRICTED-SERVICES"]
    }
  }

  dynamic "status" {
    for_each = var.vpcsc_enforce ? [1] : []

    content {
      resources           = local.perimeter_resources
      restricted_services = var.vpcsc_restricted_services

      vpc_accessible_services {
        enable_restriction = true
        allowed_services   = ["RESTRICTED-SERVICES"]
      }
    }
  }

  depends_on = [google_project_service.apis]
}
