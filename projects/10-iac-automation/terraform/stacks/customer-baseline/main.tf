locals {
  name = "${var.customer_code}-${var.environment}"
  tags = {
    customer    = var.customer_code
    environment = var.environment
    owner       = var.owner
    cost-centre = var.cost_centre
    managed-by  = "terraform"
  }
}

resource "azurerm_resource_group" "workload" {
  name     = "rg-${local.name}-workload"
  location = var.location
  tags     = local.tags
}

module "network" {
  source              = "../../modules/spoke-network"
  name                = local.name
  resource_group_name = azurerm_resource_group.workload.name
  location            = var.location
  address_space       = var.address_space
  subnets             = var.subnets
  hub_vnet_id         = var.hub_vnet_id
  tags                = local.tags
}

module "storage" {
  source                     = "../../modules/secure-storage"
  name                       = substr("st${var.customer_code}${var.environment}data", 0, 24)
  resource_group_name        = azurerm_resource_group.workload.name
  location                   = var.location
  replication_type           = var.environment == "prod" ? "ZRS" : "LRS"
  log_analytics_workspace_id = var.log_analytics_workspace_id
  tags                       = local.tags
}
