terraform {
  required_version = ">= 1.6.0"

  required_providers {
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 3.0"
    }
  }
}

# Sign in with the Azure CLI, a workload identity (OIDC) or ARM_* environment variables.
# The identity needs these Microsoft Graph application permissions, with admin consent:
#   Policy.ReadWrite.ConditionalAccess, Policy.Read.All, Group.ReadWrite.All,
#   Application.ReadWrite.All, Directory.Read.All
provider "azuread" {}

data "azuread_client_config" "current" {}
