output "network" {
  description = "Name of the VPC."
  value       = google_compute_network.main.name
}

output "subnets" {
  description = "Subnet names by tier."
  value       = { for k, s in google_compute_subnetwork.tier : k => s.name }
}

output "tier_service_accounts" {
  description = "Service accounts the firewall rules are written against."
  value = {
    web  = google_service_account.web.email
    app  = google_service_account.app.email
    data = google_service_account.data.email
  }
}

output "audit_reader_role" {
  description = "Custom read only role for the audit scripts."
  value       = google_project_iam_custom_role.audit_reader.id
}

output "audit_sink_writer_identity" {
  description = "Grant this identity roles/logging.bucketWriter on the destination when central_log_destination is a different project."
  value       = google_logging_project_sink.audit.writer_identity
}

output "security_policy" {
  description = "Cloud Armor policy name."
  value       = google_compute_security_policy.edge.name
}

output "cloud_run_url" {
  description = "Cloud Run service URL. Reachable only from inside the VPC unless a load balancer exists."
  value       = var.enable_cloud_run ? google_cloud_run_v2_service.app[0].uri : null
}

output "load_balancer_ip" {
  description = "Point the DNS record for lb_domain at this address."
  value       = local.lb_enabled ? google_compute_global_address.app[0].address : null
}

output "perimeter" {
  description = "VPC Service Controls perimeter name, empty when no access policy was given."
  value       = var.access_policy_id != "" ? google_access_context_manager_service_perimeter.main[0].name : null
}
