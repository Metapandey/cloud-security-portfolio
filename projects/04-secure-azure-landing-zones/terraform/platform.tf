resource "azurerm_resource_group" "platform" {
  name     = "rg-${var.prefix}-platform"
  location = var.location
  tags     = var.tags
}

resource "azurerm_log_analytics_workspace" "platform" {
  name                = "log-${var.prefix}-platform"
  resource_group_name = azurerm_resource_group.platform.name
  location            = var.location
  sku                 = "PerGB2018"
  retention_in_days   = var.log_retention_days
  tags                = var.tags
}

resource "azurerm_network_security_group" "spoke" {
  name                = "nsg-${var.prefix}-spoke"
  resource_group_name = azurerm_resource_group.platform.name
  location            = var.location
  tags                = var.tags

  security_rule {
    name                       = "deny-remote-admin-from-internet"
    priority                   = 100
    direction                  = "Inbound"
    access                     = "Deny"
    protocol                   = "*"
    source_address_prefix      = "Internet"
    source_port_range          = "*"
    destination_address_prefix = "*"
    destination_port_ranges    = ["22", "3389"]
  }
}

locals {
  firewall_subnet = cidrsubnet(var.hub_address_space, 4, 0)
  firewall_ip     = cidrhost(local.firewall_subnet, 4)
  spoke_subnets = {
    snet-app  = cidrsubnet(var.spoke_address_space, 2, 0)
    snet-data = cidrsubnet(var.spoke_address_space, 2, 1)
  }
}

resource "azurerm_virtual_network" "hub" {
  name                = "vnet-${var.prefix}-hub"
  resource_group_name = azurerm_resource_group.platform.name
  location            = var.location
  address_space       = [var.hub_address_space]
  tags                = var.tags
}

resource "azurerm_subnet" "firewall" {
  name                 = "AzureFirewallSubnet"
  resource_group_name  = azurerm_resource_group.platform.name
  virtual_network_name = azurerm_virtual_network.hub.name
  address_prefixes     = [local.firewall_subnet]
}

resource "azurerm_subnet" "gateway" {
  name                 = "GatewaySubnet"
  resource_group_name  = azurerm_resource_group.platform.name
  virtual_network_name = azurerm_virtual_network.hub.name
  address_prefixes     = [cidrsubnet(var.hub_address_space, 5, 2)]
}

resource "azurerm_subnet" "hub_mgmt" {
  name                 = "snet-mgmt"
  resource_group_name  = azurerm_resource_group.platform.name
  virtual_network_name = azurerm_virtual_network.hub.name
  address_prefixes     = [cidrsubnet(var.hub_address_space, 4, 2)]
}

resource "azurerm_subnet_network_security_group_association" "hub_mgmt" {
  subnet_id                 = azurerm_subnet.hub_mgmt.id
  network_security_group_id = azurerm_network_security_group.spoke.id
}

resource "azurerm_virtual_network" "spoke" {
  name                = "vnet-${var.prefix}-spoke-corp"
  resource_group_name = azurerm_resource_group.platform.name
  location            = var.location
  address_space       = [var.spoke_address_space]
  tags                = var.tags
}

resource "azurerm_subnet" "spoke" {
  for_each             = local.spoke_subnets
  name                 = each.key
  resource_group_name  = azurerm_resource_group.platform.name
  virtual_network_name = azurerm_virtual_network.spoke.name
  address_prefixes     = [each.value]
}

resource "azurerm_subnet" "spoke_pe" {
  name                 = "snet-pe"
  resource_group_name  = azurerm_resource_group.platform.name
  virtual_network_name = azurerm_virtual_network.spoke.name
  address_prefixes     = [cidrsubnet(var.spoke_address_space, 4, 8)]
}

resource "azurerm_subnet_network_security_group_association" "spoke" {
  for_each                  = merge({ for k, s in azurerm_subnet.spoke : k => s.id }, { snet-pe = azurerm_subnet.spoke_pe.id })
  subnet_id                 = each.value
  network_security_group_id = azurerm_network_security_group.spoke.id
}

resource "azurerm_virtual_network_peering" "hub_to_spoke" {
  name                      = "peer-hub-to-spoke"
  resource_group_name       = azurerm_resource_group.platform.name
  virtual_network_name      = azurerm_virtual_network.hub.name
  remote_virtual_network_id = azurerm_virtual_network.spoke.id
  allow_forwarded_traffic   = true
  allow_gateway_transit     = false
}

resource "azurerm_virtual_network_peering" "spoke_to_hub" {
  name                      = "peer-spoke-to-hub"
  resource_group_name       = azurerm_resource_group.platform.name
  virtual_network_name      = azurerm_virtual_network.spoke.name
  remote_virtual_network_id = azurerm_virtual_network.hub.id
  allow_forwarded_traffic   = true
}

# Optional firewall and forced routing
resource "azurerm_public_ip" "firewall" {
  count               = var.deploy_firewall ? 1 : 0
  name                = "pip-${var.prefix}-fw"
  resource_group_name = azurerm_resource_group.platform.name
  location            = var.location
  allocation_method   = "Static"
  sku                 = "Standard"
  zones               = ["1", "2", "3"]
  tags                = var.tags
}

resource "azurerm_firewall_policy" "hub" {
  count                    = var.deploy_firewall ? 1 : 0
  name                     = "afwp-${var.prefix}-hub"
  resource_group_name      = azurerm_resource_group.platform.name
  location                 = var.location
  sku                      = "Standard"
  threat_intelligence_mode = "Deny"
  tags                     = var.tags
}

# The firewall blocks everything that no rule allows. Without these rules the default route
# below would cut every spoke server off from updates, sign-in and monitoring.
resource "azurerm_firewall_policy_rule_collection_group" "egress" {
  count              = var.deploy_firewall ? 1 : 0
  name               = "rcg-spoke-egress"
  firewall_policy_id = azurerm_firewall_policy.hub[0].id
  priority           = 500

  network_rule_collection {
    name     = "azure-platform"
    priority = 100
    action   = "Allow"

    rule {
      name                  = "azure-services"
      protocols             = ["TCP"]
      source_addresses      = [var.spoke_address_space]
      destination_addresses = ["AzureActiveDirectory", "AzureMonitor", "AzureResourceManager"]
      destination_ports     = ["443"]
    }
  }

  application_rule_collection {
    name     = "updates"
    priority = 200
    action   = "Allow"

    rule {
      name                  = "windows-update"
      source_addresses      = [var.spoke_address_space]
      destination_fqdn_tags = ["WindowsUpdate"]

      protocols {
        type = "Http"
        port = 80
      }
      protocols {
        type = "Https"
        port = 443
      }
    }

    dynamic "rule" {
      for_each = length(var.allowed_egress_fqdns) > 0 ? [1] : []
      content {
        name              = "allowed-hosts"
        source_addresses  = [var.spoke_address_space]
        destination_fqdns = var.allowed_egress_fqdns

        protocols {
          type = "Http"
          port = 80
        }
        protocols {
          type = "Https"
          port = 443
        }
      }
    }
  }
}

resource "azurerm_firewall" "hub" {
  count               = var.deploy_firewall ? 1 : 0
  name                = "afw-${var.prefix}-hub"
  resource_group_name = azurerm_resource_group.platform.name
  location            = var.location
  sku_name            = "AZFW_VNet"
  sku_tier            = "Standard"
  firewall_policy_id  = azurerm_firewall_policy.hub[0].id
  zones               = ["1", "2", "3"]
  tags                = var.tags

  ip_configuration {
    name                 = "ipconfig"
    subnet_id            = azurerm_subnet.firewall.id
    public_ip_address_id = azurerm_public_ip.firewall[0].id
  }

  depends_on = [azurerm_firewall_policy_rule_collection_group.egress]
}

# Blocked requests show up here, which is how the allow list is maintained.
resource "azurerm_monitor_diagnostic_setting" "firewall" {
  count                      = var.deploy_firewall ? 1 : 0
  name                       = "fw-to-law"
  target_resource_id         = azurerm_firewall.hub[0].id
  log_analytics_workspace_id = azurerm_log_analytics_workspace.platform.id

  enabled_log {
    category_group = "allLogs"
  }
}

resource "azurerm_route_table" "spoke" {
  count                         = var.deploy_firewall ? 1 : 0
  name                          = "rt-${var.prefix}-spoke"
  resource_group_name           = azurerm_resource_group.platform.name
  location                      = var.location
  bgp_route_propagation_enabled = false
  tags                          = var.tags

  route {
    name                   = "default-to-firewall"
    address_prefix         = "0.0.0.0/0"
    next_hop_type          = "VirtualAppliance"
    next_hop_in_ip_address = local.firewall_ip
  }
}

resource "azurerm_subnet_route_table_association" "spoke" {
  for_each       = var.deploy_firewall ? azurerm_subnet.spoke : {}
  subnet_id      = each.value.id
  route_table_id = azurerm_route_table.spoke[0].id

  # Send traffic to the firewall only once it runs and has its rules.
  depends_on = [azurerm_firewall.hub]
}
