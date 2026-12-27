locals {
  name = "${var.name_prefix}-${var.environment}"
  azs  = slice(data.aws_availability_zones.available.names, 0, 2)
}

data "aws_availability_zones" "available" {
  state = "available"
}

resource "aws_vpc" "dr" {
  cidr_block           = var.vpc_cidr
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = { Name = "vpc-${local.name}" }
}

resource "aws_internet_gateway" "dr" {
  vpc_id = aws_vpc.dr.id
  tags   = { Name = "igw-${local.name}" }
}

resource "aws_subnet" "public" {
  count                   = 2
  vpc_id                  = aws_vpc.dr.id
  cidr_block              = var.public_subnet_cidrs[count.index]
  availability_zone       = local.azs[count.index]
  map_public_ip_on_launch = false

  tags = { Name = "snet-${local.name}-public-${count.index + 1}" }
}

resource "aws_subnet" "private" {
  count             = 2
  vpc_id            = aws_vpc.dr.id
  cidr_block        = var.private_subnet_cidrs[count.index]
  availability_zone = local.azs[count.index]

  tags = { Name = "snet-${local.name}-private-${count.index + 1}" }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.dr.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.dr.id
  }

  tags = { Name = "rt-${local.name}-public" }
}

resource "aws_route_table_association" "public" {
  count          = 2
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

# Private subnets have no internet route. They reach the primary site over the VPN.
resource "aws_route_table" "private" {
  vpc_id = aws_vpc.dr.id
  tags   = { Name = "rt-${local.name}-private" }
}

resource "aws_route_table_association" "private" {
  count          = 2
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private.id
}

# ---------------------------------------------------------------- Security groups
# All rules use the standalone rule resources. Mixing them with inline rules makes
# Terraform overwrite rules on every apply.

resource "aws_security_group" "alb" {
  name        = "sg-${local.name}-alb"
  description = "Load balancer"
  vpc_id      = aws_vpc.dr.id
}

resource "aws_security_group" "app" {
  name        = "sg-${local.name}-app"
  description = "Application tier"
  vpc_id      = aws_vpc.dr.id
}

resource "aws_security_group" "db" {
  name        = "sg-${local.name}-db"
  description = "PostgreSQL database"
  vpc_id      = aws_vpc.dr.id
}

resource "aws_security_group" "endpoints" {
  name        = "sg-${local.name}-endpoints"
  description = "VPC interface endpoints"
  vpc_id      = aws_vpc.dr.id
}

# Load balancer
resource "aws_vpc_security_group_ingress_rule" "alb_https" {
  for_each          = var.approved_https_sources
  security_group_id = aws_security_group.alb.id
  description       = "HTTPS from an approved source"
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
  cidr_ipv4         = each.value
}

resource "aws_vpc_security_group_ingress_rule" "alb_http" {
  for_each          = var.approved_https_sources
  security_group_id = aws_security_group.alb.id
  description       = "HTTP, redirected to HTTPS"
  from_port         = 80
  to_port           = 80
  ip_protocol       = "tcp"
  cidr_ipv4         = each.value
}

resource "aws_vpc_security_group_egress_rule" "alb_to_app" {
  security_group_id            = aws_security_group.alb.id
  description                  = "To the application tier"
  from_port                    = var.app_port
  to_port                      = var.app_port
  ip_protocol                  = "tcp"
  referenced_security_group_id = aws_security_group.app.id
}

# Application tier
resource "aws_vpc_security_group_ingress_rule" "app_from_alb" {
  security_group_id            = aws_security_group.app.id
  description                  = "From the load balancer"
  from_port                    = var.app_port
  to_port                      = var.app_port
  ip_protocol                  = "tcp"
  referenced_security_group_id = aws_security_group.alb.id
}

resource "aws_vpc_security_group_egress_rule" "app_to_vpc" {
  security_group_id = aws_security_group.app.id
  description       = "To the VPC (database and endpoints)"
  ip_protocol       = "-1"
  cidr_ipv4         = var.vpc_cidr
}

resource "aws_vpc_security_group_egress_rule" "app_to_primary" {
  security_group_id = aws_security_group.app.id
  description       = "To the primary site over the VPN"
  ip_protocol       = "-1"
  cidr_ipv4         = var.primary_site_cidr
}

# Database
# The AWS database is the subscriber, so it opens the replication connection to the primary.
resource "aws_vpc_security_group_egress_rule" "db_to_primary" {
  security_group_id = aws_security_group.db.id
  description       = "Logical replication from the primary over the VPN"
  from_port         = 5432
  to_port           = 5432
  ip_protocol       = "tcp"
  cidr_ipv4         = var.primary_site_cidr
}

resource "aws_vpc_security_group_ingress_rule" "db_from_app" {
  security_group_id            = aws_security_group.db.id
  description                  = "PostgreSQL from the application tier"
  from_port                    = 5432
  to_port                      = 5432
  ip_protocol                  = "tcp"
  referenced_security_group_id = aws_security_group.app.id
}

resource "aws_vpc_security_group_ingress_rule" "db_from_primary" {
  security_group_id = aws_security_group.db.id
  description       = "Replication traffic from the primary site over the VPN"
  from_port         = 5432
  to_port           = 5432
  ip_protocol       = "tcp"
  cidr_ipv4         = var.primary_site_cidr
}

# VPC endpoints
resource "aws_vpc_security_group_ingress_rule" "endpoints_https" {
  security_group_id = aws_security_group.endpoints.id
  description       = "HTTPS from inside the VPC"
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
  cidr_ipv4         = var.vpc_cidr
}

# New VPC only. Workloads use explicitly scoped groups.
resource "aws_default_security_group" "closed" {
  vpc_id = aws_vpc.dr.id
  tags   = { Name = "default-deny" }
}
