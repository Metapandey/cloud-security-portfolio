# One service account per tier. Firewall rules refer to these identities, so a rule
# follows the workload and nobody can join a tier by setting a network tag.
resource "google_service_account" "web" {
  account_id   = "${var.name_prefix}-web"
  display_name = "Web tier workloads"
  depends_on   = [google_project_service.apis]
}

resource "google_service_account" "app" {
  account_id   = "${var.name_prefix}-app"
  display_name = "App tier workloads"
  depends_on   = [google_project_service.apis]
}

resource "google_service_account" "data" {
  account_id   = "${var.name_prefix}-data"
  display_name = "Data tier workloads"
  depends_on   = [google_project_service.apis]
}

resource "google_service_account" "run" {
  account_id   = "${var.name_prefix}-run"
  display_name = "Cloud Run service identity"
  depends_on   = [google_project_service.apis]
}

resource "google_service_account" "gke_nodes" {
  count = var.enable_gke ? 1 : 0

  account_id   = "${var.name_prefix}-gke-nodes"
  display_name = "GKE node identity"
  depends_on   = [google_project_service.apis]
}

locals {
  workload_accounts = {
    web  = google_service_account.web.email
    app  = google_service_account.app.email
    data = google_service_account.data.email
    run  = google_service_account.run.email
  }

  # Only what a workload needs to write its own logs and metrics.
  workload_roles = ["roles/logging.logWriter", "roles/monitoring.metricWriter"]

  workload_bindings = {
    for pair in setproduct(keys(local.workload_accounts), local.workload_roles) :
    "${pair[0]}-${pair[1]}" => { account = pair[0], role = pair[1] }
  }

  gke_node_roles = [
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/monitoring.viewer",
    "roles/artifactregistry.reader",
  ]
}

resource "google_project_iam_member" "workload" {
  for_each = local.workload_bindings

  project = var.project_id
  role    = each.value.role
  member  = "serviceAccount:${local.workload_accounts[each.value.account]}"
}

resource "google_project_iam_member" "gke_nodes" {
  for_each = var.enable_gke ? toset(local.gke_node_roles) : toset([])

  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.gke_nodes[0].email}"
}

# Read only role for the audit scripts and the security team. It cannot change anything.
resource "google_project_iam_custom_role" "audit_reader" {
  role_id     = "securityAuditReader"
  title       = "Security audit reader"
  description = "Read only access for the project 16 audit scripts and reviewers"
  permissions = [
    "compute.firewalls.get",
    "compute.firewalls.list",
    "compute.networks.get",
    "compute.networks.list",
    "compute.subnetworks.list",
    "iam.serviceAccountKeys.list",
    "iam.serviceAccounts.get",
    "iam.serviceAccounts.list",
    "logging.logEntries.list",
    "logging.sinks.list",
    "resourcemanager.projects.getIamPolicy",
    "storage.buckets.getIamPolicy",
    "storage.buckets.list",
  ]
}

resource "google_project_iam_member" "audit_reader" {
  for_each = toset(var.security_reviewer_members)

  project = var.project_id
  role    = google_project_iam_custom_role.audit_reader.id
  member  = each.value
}
