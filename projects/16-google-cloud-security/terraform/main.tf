data "google_project" "this" {
  project_id = var.project_id
}

locals {
  lb_enabled     = var.enable_cloud_run && var.lb_domain != ""
  perimeter_name = replace("${var.name_prefix}_perimeter", "-", "_")

  apis = toset(concat(
    [
      "compute.googleapis.com",
      "cloudresourcemanager.googleapis.com",
      "iam.googleapis.com",
      "logging.googleapis.com",
      "monitoring.googleapis.com",
      "dns.googleapis.com",
      "orgpolicy.googleapis.com",
    ],
    var.enable_cloud_run ? ["run.googleapis.com"] : [],
    var.enable_gke ? ["container.googleapis.com"] : [],
    var.access_policy_id != "" ? ["accesscontextmanager.googleapis.com"] : [],
  ))
}

resource "google_project_service" "apis" {
  for_each = local.apis

  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}
