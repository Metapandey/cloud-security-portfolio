terraform {
  required_version = ">= 1.6.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
  }

  # Partial configuration. The pipeline passes the key per customer:
  # terraform init -backend-config=../../customers/backend.hcl -backend-config="key=<customer>.tfstate"
  backend "azurerm" {}
}

provider "azurerm" {
  features {}
  subscription_id     = var.subscription_id
  storage_use_azuread = true
}
