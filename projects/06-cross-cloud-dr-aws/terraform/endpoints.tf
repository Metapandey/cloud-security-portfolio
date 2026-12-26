# The private subnets have no internet route, so AWS services are reached through interface
# endpoints: Systems Manager for Session Manager, Secrets Manager for the database login.

locals {
  endpoint_services = ["ssm", "ssmmessages", "ec2messages", "secretsmanager"]
}

resource "aws_vpc_endpoint" "ssm" {
  for_each = toset(local.endpoint_services)

  vpc_id              = aws_vpc.dr.id
  service_name        = "com.amazonaws.${var.aws_region}.${each.key}"
  vpc_endpoint_type   = "Interface"
  subnet_ids          = aws_subnet.private[*].id
  security_group_ids  = [aws_security_group.endpoints.id]
  private_dns_enabled = true

  tags = { Name = "vpce-${local.name}-${each.key}" }
}
