output "circuit_service_key" {
  description = "Give this to the connectivity provider."
  value       = azurerm_express_route_circuit.this.service_key
  sensitive   = true
}

output "hub_vnet_id" {
  value = azurerm_virtual_network.hub.id
}

output "gateway_id" {
  value = azurerm_virtual_network_gateway.er.id
}
