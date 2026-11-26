variable "customer_subscription_id" {
  description = "Subscription to delegate to the provider tenant."
  type        = string
}

variable "managing_tenant_id" {
  description = "Tenant ID of the managing (service provider) tenant."
  type        = string
}

variable "offer_name" {
  type    = string
  default = "Contoso Managed Services: baseline operations"
}

variable "offer_description" {
  type    = string
  default = "Read-only monitoring and security visibility for the managed subscription."
}

variable "authorizations" {
  description = "Standing access: provider group object ID and built-in role definition GUID."
  type = list(object({
    principal_id           = string
    principal_display_name = string
    role_definition_id     = string
  }))
}

variable "eligible_authorizations" {
  description = "Just-in-time roles activated with MFA and approval. Empty list for a read-only offer."
  type = list(object({
    principal_id           = string
    principal_display_name = string
    role_definition_id     = string
    max_activation         = string
    approvers = list(object({
      principal_id           = string
      principal_display_name = string
    }))
  }))
  default = []
}
