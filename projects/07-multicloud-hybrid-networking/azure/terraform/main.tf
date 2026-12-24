resource "azurerm_resource_group" "hub" {
  name     = "rg-${var.prefix}-network"
  location = var.location
  tags     = var.tags
}

resource "azurerm_virtual_network" "hub" {
  name                = "${var.prefix}-vnet"
  resource_group_name = azurerm_resource_group.hub.name
  location            = var.location
  address_space       = [var.hub_address_prefix]
  tags                = var.tags
}

resource "azurerm_subnet" "gateway" {
  name                 = "GatewaySubnet"
  resource_group_name  = azurerm_resource_group.hub.name
  virtual_network_name = azurerm_virtual_network.hub.name
  address_prefixes     = [var.gateway_subnet_prefix]
}

resource "azurerm_subnet" "firewall" {
  name                 = "AzureFirewallSubnet"
  resource_group_name  = azurerm_resource_group.hub.name
  virtual_network_name = azurerm_virtual_network.hub.name
  address_prefixes     = [var.firewall_subnet_prefix]
}

resource "azurerm_public_ip" "ergw" {
  name                = "${var.prefix}-ergw-pip"
  resource_group_name = azurerm_resource_group.hub.name
  location            = var.location
  allocation_method   = "Static"
  sku                 = "Standard"
  zones               = ["1", "2", "3"]
  tags                = var.tags
}

resource "azurerm_virtual_network_gateway" "er" {
  name                = "${var.prefix}-ergw"
  resource_group_name = azurerm_resource_group.hub.name
  location            = var.location
  type                = "ExpressRoute"
  sku                 = "ErGw1AZ"
  tags                = var.tags

  ip_configuration {
    name                 = "default"
    public_ip_address_id = azurerm_public_ip.ergw.id
    subnet_id            = azurerm_subnet.gateway.id
  }
}

resource "azurerm_express_route_circuit" "this" {
  name                     = "${var.prefix}-er"
  resource_group_name      = azurerm_resource_group.hub.name
  location                 = var.location
  service_provider_name    = var.service_provider_name
  peering_location         = var.peering_location
  bandwidth_in_mbps        = var.bandwidth_in_mbps
  allow_classic_operations = false
  tags                     = var.tags

  sku {
    tier   = "Standard"
    family = "MeteredData"
  }
}

resource "azurerm_express_route_circuit_peering" "private" {
  count                         = var.configure_private_peering ? 1 : 0
  peering_type                  = "AzurePrivatePeering"
  express_route_circuit_name    = azurerm_express_route_circuit.this.name
  resource_group_name           = azurerm_resource_group.hub.name
  peer_asn                      = var.peer_asn
  primary_peer_address_prefix   = var.primary_peer_prefix
  secondary_peer_address_prefix = var.secondary_peer_prefix
  vlan_id                       = var.vlan_id
  shared_key                    = var.peering_shared_key
}

resource "azurerm_virtual_network_gateway_connection" "er" {
  count                      = var.deploy_connection ? 1 : 0
  name                       = "${var.prefix}-er-conn"
  resource_group_name        = azurerm_resource_group.hub.name
  location                   = var.location
  type                       = "ExpressRoute"
  virtual_network_gateway_id = azurerm_virtual_network_gateway.er.id
  express_route_circuit_id   = azurerm_express_route_circuit.this.id
  routing_weight             = 10
  tags                       = var.tags

  depends_on = [azurerm_express_route_circuit_peering.private]
}

resource "azurerm_monitor_diagnostic_setting" "circuit" {
  count                      = var.log_analytics_workspace_id == "" ? 0 : 1
  name                       = "send-to-law"
  target_resource_id         = azurerm_express_route_circuit.this.id
  log_analytics_workspace_id = var.log_analytics_workspace_id

  enabled_metric {
    category = "AllMetrics"
  }
}

resource "azurerm_monitor_diagnostic_setting" "gateway" {
  count                      = var.log_analytics_workspace_id == "" ? 0 : 1
  name                       = "send-to-law"
  target_resource_id         = azurerm_virtual_network_gateway.er.id
  log_analytics_workspace_id = var.log_analytics_workspace_id

  enabled_log {
    category_group = "allLogs"
  }

  enabled_metric {
    category = "AllMetrics"
  }
}
