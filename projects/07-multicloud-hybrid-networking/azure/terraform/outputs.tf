output "hub_vnet_id" {
  value = azurerm_virtual_network.hub.id
}

output "gateway_id" {
  value = azurerm_virtual_network_gateway.er.id
}
