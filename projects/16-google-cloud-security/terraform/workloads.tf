# Cloud Run: private by default. Ingress is internal only until a load balancer exists.
resource "google_cloud_run_v2_service" "app" {
  count = var.enable_cloud_run ? 1 : 0

  name     = "${var.name_prefix}-app"
  location = var.region
  ingress  = local.lb_enabled ? "INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER" : "INGRESS_TRAFFIC_INTERNAL_ONLY"

  template {
    service_account = google_service_account.run.email

    scaling {
      max_instance_count = 5
    }

    vpc_access {
      egress = "ALL_TRAFFIC"

      network_interfaces {
        network    = google_compute_network.main.name
        subnetwork = google_compute_subnetwork.tier["app"].name
      }
    }

    containers {
      image = var.cloud_run_image

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }
    }
  }

  depends_on = [google_project_service.apis]
}

resource "google_cloud_run_v2_service_iam_member" "public" {
  count = var.enable_cloud_run && var.public_invoker ? 1 : 0

  project  = var.project_id
  location = var.region
  name     = google_cloud_run_v2_service.app[0].name
  role     = "roles/run.invoker"
  member   = "allUsers"

  lifecycle {
    precondition {
      condition     = local.lb_enabled
      error_message = "public_invoker needs lb_domain, so that the load balancer and Cloud Armor sit in front of the service."
    }
  }
}

# GKE Autopilot: private nodes, private control plane, workload identity, binary authorization.
resource "google_container_cluster" "main" {
  count = var.enable_gke ? 1 : 0

  name                = "${var.name_prefix}-gke"
  location            = var.region
  enable_autopilot    = true
  network             = google_compute_network.main.id
  subnetwork          = google_compute_subnetwork.tier["app"].id
  deletion_protection = var.gke_deletion_protection

  release_channel {
    channel = "REGULAR"
  }

  ip_allocation_policy {}

  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = var.gke_private_endpoint
    master_ipv4_cidr_block  = var.gke_master_cidr
  }

  master_authorized_networks_config {
    dynamic "cidr_blocks" {
      for_each = var.subnets

      content {
        cidr_block   = cidr_blocks.value.cidr
        display_name = cidr_blocks.key
      }
    }
  }

  workload_identity_config {
    workload_pool = "${var.project_id}.svc.id.goog"
  }

  binary_authorization {
    evaluation_mode = "PROJECT_SINGLETON_POLICY_ENFORCE"
  }

  security_posture_config {
    mode               = "BASIC"
    vulnerability_mode = "VULNERABILITY_BASIC"
  }

  cluster_autoscaling {
    auto_provisioning_defaults {
      service_account = google_service_account.gke_nodes[0].email
      oauth_scopes    = ["https://www.googleapis.com/auth/cloud-platform"]
    }
  }

  depends_on = [google_project_service.apis, google_project_iam_member.gke_nodes]
}
