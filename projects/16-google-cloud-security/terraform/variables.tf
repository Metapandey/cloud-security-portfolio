variable "project_id" {
  description = "Project that receives the baseline. The default is a placeholder, replace it."
  type        = string
  default     = "contoso-security-lab"
}

variable "region" {
  description = "Region for the subnets, Cloud Run, GKE and the audit log bucket."
  type        = string
  default     = "europe-west1"
}

variable "name_prefix" {
  description = "Prefix for resource names."
  type        = string
  default     = "contoso"
}

variable "subnets" {
  description = "One subnet per tier. The keys web, app and data are required because the firewall rules and workloads refer to them."
  type = map(object({
    cidr = string
  }))
  default = {
    web  = { cidr = "10.40.0.0/24" }
    app  = { cidr = "10.40.1.0/24" }
    data = { cidr = "10.40.2.0/24" }
  }

  validation {
    condition     = alltrue([for k in ["web", "app", "data"] : contains(keys(var.subnets), k)])
    error_message = "The subnets map must contain the keys web, app and data."
  }
}

variable "flow_log_sampling" {
  description = "Share of packets sampled by VPC flow logs, from 0.0 to 1.0."
  type        = number
  default     = 0.5
}

variable "audit_retention_days" {
  description = "Days the audit log bucket keeps entries. Set it from your legal and audit needs."
  type        = number
  default     = 400
}

variable "lock_audit_bucket" {
  description = "Lock the retention period of the audit log bucket. This cannot be undone, so leave it false in a lab."
  type        = bool
  default     = false
}

variable "central_log_destination" {
  description = "Optional destination for the audit sink in a central logging project, for example logging.googleapis.com/projects/ID/locations/LOC/buckets/NAME. Empty keeps the logs in this project."
  type        = string
  default     = ""
}

variable "enable_data_access_logs" {
  description = "Turn on admin read, data read and data write audit logs for all services. It adds log volume and cost."
  type        = bool
  default     = true
}

variable "enforce_org_policies" {
  description = "Set project level organisation policies. Needs the Organization Policy Administrator role, so a lab without it leaves this false."
  type        = bool
  default     = false
}

variable "allowed_locations" {
  description = "Value groups or locations for the resource location policy, used when enforce_org_policies is true."
  type        = list(string)
  default     = ["in:eu-locations"]
}

variable "security_reviewer_members" {
  description = "Members that get the read only security audit role, for example group:secops@contoso.example."
  type        = list(string)
  default     = []
}

variable "alert_email" {
  description = "Email address for security change alerts. Empty creates no alert policies."
  type        = string
  default     = ""
}

variable "enable_cloud_run" {
  description = "Deploy the sample Cloud Run service with internal only ingress."
  type        = bool
  default     = true
}

variable "cloud_run_image" {
  description = "Container image for the sample service. The default is Google's public hello image."
  type        = string
  default     = "us-docker.pkg.dev/cloudrun/container/hello"
}

variable "public_invoker" {
  description = "Let anyone invoke the Cloud Run service. Only valid together with lb_domain, because the load balancer and Cloud Armor are then the front door."
  type        = bool
  default     = false
}

variable "lb_domain" {
  description = "Domain for the external HTTPS load balancer in front of Cloud Run. Empty creates no load balancer and keeps ingress internal only."
  type        = string
  default     = ""
}

variable "armor_preview" {
  description = "Run Cloud Armor rules in preview mode, which logs matches without blocking. Switch to false after tuning, see runbooks/05-cloud-armor-tuning.md."
  type        = bool
  default     = true
}

variable "rate_limit_per_minute" {
  description = "Requests per minute per client IP before Cloud Armor returns 429."
  type        = number
  default     = 600
}

variable "blocked_region_codes" {
  description = "Two letter region codes that Cloud Armor denies. Empty means no geography rule."
  type        = list(string)
  default     = []
}

variable "enable_gke" {
  description = "Create a private GKE Autopilot cluster."
  type        = bool
  default     = false
}

variable "gke_master_cidr" {
  description = "Private range for the GKE control plane. It must not overlap any subnet."
  type        = string
  default     = "172.16.0.0/28"
}

variable "gke_private_endpoint" {
  description = "Keep the GKE control plane reachable only from inside the VPC. Reach it through IAP or a bastion."
  type        = bool
  default     = true
}

variable "gke_deletion_protection" {
  description = "Block terraform destroy on the GKE cluster. Set false in a lab."
  type        = bool
  default     = true
}

variable "access_policy_id" {
  description = "Numeric ID of an organisation access policy. Empty skips the VPC Service Controls perimeter."
  type        = string
  default     = ""
}

variable "vpcsc_enforce" {
  description = "Enforce the perimeter. False keeps it in dry run, which logs violations without blocking."
  type        = bool
  default     = false
}

variable "vpcsc_restricted_services" {
  description = "Services the perimeter protects."
  type        = list(string)
  default = [
    "storage.googleapis.com",
    "bigquery.googleapis.com",
    "secretmanager.googleapis.com",
    "cloudkms.googleapis.com",
    "logging.googleapis.com",
    "run.googleapis.com",
  ]
}
