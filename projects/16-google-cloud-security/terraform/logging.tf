locals {
  audit_filter = "logName:\"cloudaudit.googleapis.com\""

  # Each alert fires on one kind of change. The filters use Admin Activity logs, which are always on.
  log_alerts = {
    iam_policy_change = {
      name   = "IAM policy changed"
      filter = "logName:\"cloudaudit.googleapis.com%2Factivity\" AND protoPayload.methodName=\"SetIamPolicy\""
      doc    = "Someone changed an IAM policy. Check the principal and the role against the change ticket."
    }
    firewall_change = {
      name   = "Firewall rule changed"
      filter = "logName:\"cloudaudit.googleapis.com%2Factivity\" AND resource.type=\"gce_firewall_rule\" AND protoPayload.methodName:\"compute.firewalls.\""
      doc    = "A firewall rule was created, changed or deleted. Run scripts/gcp_firewall_audit.py on a fresh export."
    }
    service_account_key_created = {
      name   = "Service account key created"
      filter = "logName:\"cloudaudit.googleapis.com%2Factivity\" AND protoPayload.methodName=\"google.iam.admin.v1.CreateServiceAccountKey\""
      doc    = "A user-managed key was created. The baseline forbids them, so find the owner and move to workload identity."
    }
    org_policy_change = {
      name   = "Organisation policy changed"
      filter = "logName:\"cloudaudit.googleapis.com%2Factivity\" AND protoPayload.methodName:\"OrgPolicy\""
      doc    = "A guardrail was changed. Confirm there is an approved exception."
    }
  }
}

# Admin read, data read and data write logs for every service.
resource "google_project_iam_audit_config" "all" {
  count = var.enable_data_access_logs ? 1 : 0

  project = var.project_id
  service = "allServices"

  audit_log_config {
    log_type = "ADMIN_READ"
  }

  audit_log_config {
    log_type = "DATA_READ"
  }

  audit_log_config {
    log_type = "DATA_WRITE"
  }
}

resource "google_logging_project_bucket_config" "audit" {
  project        = var.project_id
  location       = var.region
  bucket_id      = "${var.name_prefix}-security-audit"
  retention_days = var.audit_retention_days
  locked         = var.lock_audit_bucket
  description    = "Audit logs kept longer than the default bucket"
  depends_on     = [google_project_service.apis]
}

resource "google_logging_project_sink" "audit" {
  name                   = "${var.name_prefix}-audit-sink"
  destination            = var.central_log_destination != "" ? var.central_log_destination : "logging.googleapis.com/${google_logging_project_bucket_config.audit.id}"
  filter                 = local.audit_filter
  unique_writer_identity = true
}

resource "google_monitoring_notification_channel" "email" {
  count = var.alert_email != "" ? 1 : 0

  display_name = "${var.name_prefix} security alerts"
  type         = "email"

  labels = {
    email_address = var.alert_email
  }

  depends_on = [google_project_service.apis]
}

resource "google_monitoring_alert_policy" "log_alert" {
  for_each = { for k, v in local.log_alerts : k => v if var.alert_email != "" }

  display_name          = "${var.name_prefix}: ${each.value.name}"
  combiner              = "OR"
  notification_channels = [google_monitoring_notification_channel.email[0].id]

  conditions {
    display_name = each.value.name

    condition_matched_log {
      filter = each.value.filter
    }
  }

  alert_strategy {
    notification_rate_limit {
      period = "300s"
    }
  }

  documentation {
    content   = each.value.doc
    mime_type = "text/markdown"
  }
}
