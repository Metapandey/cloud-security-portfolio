# Project level guardrails. They need the Organization Policy Administrator role,
# so enforce_org_policies stays false until you hold it.
locals {
  boolean_constraints = [
    "iam.disableServiceAccountKeyCreation",
    "iam.disableServiceAccountKeyUpload",
    "compute.requireOsLogin",
    "compute.disableSerialPortAccess",
    "compute.requireShieldedVm",
    "storage.uniformBucketLevelAccess",
    "storage.publicAccessPrevention",
    "sql.restrictPublicIp",
  ]
}

resource "google_org_policy_policy" "boolean" {
  for_each = var.enforce_org_policies ? toset(local.boolean_constraints) : toset([])

  name   = "projects/${var.project_id}/policies/${each.value}"
  parent = "projects/${var.project_id}"

  spec {
    rules {
      enforce = "TRUE"
    }
  }

  depends_on = [google_project_service.apis]
}

resource "google_org_policy_policy" "no_external_ip" {
  count = var.enforce_org_policies ? 1 : 0

  name   = "projects/${var.project_id}/policies/compute.vmExternalIpAccess"
  parent = "projects/${var.project_id}"

  spec {
    rules {
      deny_all = "TRUE"
    }
  }

  depends_on = [google_project_service.apis]
}

resource "google_org_policy_policy" "locations" {
  count = var.enforce_org_policies ? 1 : 0

  name   = "projects/${var.project_id}/policies/gcp.resourceLocations"
  parent = "projects/${var.project_id}"

  spec {
    rules {
      values {
        allowed_values = var.allowed_locations
      }
    }
  }

  depends_on = [google_project_service.apis]
}
