terraform {
  required_version = ">= 1.6.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

# The identity running this needs Management Group Contributor and Resource Policy Contributor at the
# tenant root group (or the parent management group), and Owner on the platform subscription.
provider "azurerm" {
  features {}
  subscription_id = var.platform_subscription_id
}

data "azurerm_client_config" "current" {}
