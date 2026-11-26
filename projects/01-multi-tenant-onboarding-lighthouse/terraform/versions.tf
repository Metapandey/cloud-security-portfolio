terraform {
  required_version = ">= 1.6.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

# Runs in the CUSTOMER tenant, as an Owner of the customer subscription.
provider "azurerm" {
  features {}
  subscription_id = var.customer_subscription_id
}
