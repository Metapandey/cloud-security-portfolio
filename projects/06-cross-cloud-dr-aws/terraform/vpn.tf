# Site to site VPN between the DR VPC and the primary Azure environment.
# The Azure side (local network gateway and connection) is created separately by the
# team that owns the primary. Use the tunnel details from the outputs.

resource "aws_vpn_gateway" "dr" {
  vpc_id = aws_vpc.dr.id
  tags   = { Name = "vgw-${local.name}" }
}

resource "aws_customer_gateway" "primary" {
  bgp_asn    = 65000
  ip_address = var.primary_vpn_public_ip
  type       = "ipsec.1"

  tags = { Name = "cgw-${local.name}-primary" }
}

resource "aws_vpn_connection" "primary" {
  vpn_gateway_id      = aws_vpn_gateway.dr.id
  customer_gateway_id = aws_customer_gateway.primary.id
  type                = "ipsec.1"
  static_routes_only  = true

  tags = { Name = "vpn-${local.name}-primary" }
}

resource "aws_vpn_connection_route" "primary" {
  vpn_connection_id      = aws_vpn_connection.primary.id
  destination_cidr_block = var.primary_site_cidr
}

# Learn the primary site range in the private route table.
resource "aws_vpn_gateway_route_propagation" "private" {
  vpn_gateway_id = aws_vpn_gateway.dr.id
  route_table_id = aws_route_table.private.id
}
