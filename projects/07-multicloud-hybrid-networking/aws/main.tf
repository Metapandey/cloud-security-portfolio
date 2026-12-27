# Transit gateway, Direct Connect gateway and a workload VPC for the AWS leg.
# Not validated or applied in the environment that built it.

resource "aws_vpc" "workload" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true

  tags = { Name = "contoso-workload" }
}

resource "aws_subnet" "private" {
  count             = length(var.private_subnet_cidrs)
  vpc_id            = aws_vpc.workload.id
  cidr_block        = var.private_subnet_cidrs[count.index]
  availability_zone = var.azs[count.index]

  tags = { Name = "contoso-private-${count.index + 1}" }
}

resource "aws_ec2_transit_gateway" "this" {
  description                     = "Hub for hybrid connectivity"
  amazon_side_asn                 = var.tgw_asn
  default_route_table_association = "disable"
  default_route_table_propagation = "disable"
  dns_support                     = "enable"

  tags = { Name = "contoso-tgw" }
}

resource "aws_ec2_transit_gateway_route_table" "workload" {
  transit_gateway_id = aws_ec2_transit_gateway.this.id
  tags               = { Name = "workload" }
}

resource "aws_ec2_transit_gateway_route_table" "onprem" {
  transit_gateway_id = aws_ec2_transit_gateway.this.id
  tags               = { Name = "onprem" }
}

resource "aws_ec2_transit_gateway_vpc_attachment" "workload" {
  transit_gateway_id = aws_ec2_transit_gateway.this.id
  vpc_id             = aws_vpc.workload.id
  subnet_ids         = aws_subnet.private[*].id

  transit_gateway_default_route_table_association = false
  transit_gateway_default_route_table_propagation = false

  tags = { Name = "workload" }
}

# The VPC attachment uses the workload table. Its routes come from the Direct Connect
# attachment through propagation. The Direct Connect attachment uses the onprem table,
# which learns the VPC range through propagation from the VPC attachment.
resource "aws_ec2_transit_gateway_route_table_association" "workload" {
  transit_gateway_attachment_id  = aws_ec2_transit_gateway_vpc_attachment.workload.id
  transit_gateway_route_table_id = aws_ec2_transit_gateway_route_table.workload.id
}

resource "aws_ec2_transit_gateway_route_table_propagation" "workload_to_onprem" {
  transit_gateway_attachment_id  = aws_ec2_transit_gateway_vpc_attachment.workload.id
  transit_gateway_route_table_id = aws_ec2_transit_gateway_route_table.onprem.id
}

resource "aws_route_table" "private" {
  vpc_id = aws_vpc.workload.id
  tags   = { Name = "contoso-private" }
}

resource "aws_route_table_association" "private" {
  count          = length(aws_subnet.private)
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private.id
}

resource "aws_route" "remote" {
  for_each               = toset(var.remote_prefixes)
  route_table_id         = aws_route_table.private.id
  destination_cidr_block = each.value
  transit_gateway_id     = aws_ec2_transit_gateway.this.id

  depends_on = [aws_ec2_transit_gateway_vpc_attachment.workload]
}

resource "aws_dx_gateway" "this" {
  name            = "contoso-dxgw"
  amazon_side_asn = var.dx_gateway_asn
}

resource "aws_dx_gateway_association" "tgw" {
  dx_gateway_id         = aws_dx_gateway.this.id
  associated_gateway_id = aws_ec2_transit_gateway.this.id
  allowed_prefixes      = var.dx_allowed_prefixes
}

# Association attachment on the transit gateway side is created by AWS.
data "aws_ec2_transit_gateway_dx_gateway_attachment" "this" {
  transit_gateway_id = aws_ec2_transit_gateway.this.id
  dx_gateway_id      = aws_dx_gateway.this.id

  depends_on = [aws_dx_gateway_association.tgw]
}

resource "aws_ec2_transit_gateway_route_table_association" "onprem" {
  transit_gateway_attachment_id  = data.aws_ec2_transit_gateway_dx_gateway_attachment.this.id
  transit_gateway_route_table_id = aws_ec2_transit_gateway_route_table.onprem.id
}

resource "aws_ec2_transit_gateway_route_table_propagation" "onprem_to_workload" {
  transit_gateway_attachment_id  = data.aws_ec2_transit_gateway_dx_gateway_attachment.this.id
  transit_gateway_route_table_id = aws_ec2_transit_gateway_route_table.workload.id
}

resource "aws_dx_transit_virtual_interface" "this" {
  count = var.dx_connection_id == "" ? 0 : 1

  connection_id    = var.dx_connection_id
  dx_gateway_id    = aws_dx_gateway.this.id
  name             = "contoso-transit-vif"
  vlan             = var.vif_vlan
  address_family   = "ipv4"
  bgp_asn          = var.vif_customer_asn
  amazon_address   = var.vif_amazon_address
  customer_address = var.vif_customer_address
  bgp_auth_key     = var.vif_bgp_auth_key
  mtu              = 8500

  depends_on = [aws_dx_gateway_association.tgw]
}

# Central logging: flow logs for the VPC go to CloudWatch Logs.
resource "aws_cloudwatch_log_group" "flow" {
  name              = "/hybrid/vpc-flow"
  retention_in_days = 90
}

data "aws_iam_policy_document" "flow_assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["vpc-flow-logs.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "flow" {
  name               = "contoso-vpc-flow-logs"
  assume_role_policy = data.aws_iam_policy_document.flow_assume.json
}

data "aws_iam_policy_document" "flow_write" {
  statement {
    actions   = ["logs:CreateLogStream", "logs:PutLogEvents", "logs:DescribeLogStreams"]
    resources = ["${aws_cloudwatch_log_group.flow.arn}:*"]
  }
}

resource "aws_iam_role_policy" "flow" {
  name   = "write-flow-logs"
  role   = aws_iam_role.flow.id
  policy = data.aws_iam_policy_document.flow_write.json
}

resource "aws_flow_log" "workload" {
  vpc_id               = aws_vpc.workload.id
  traffic_type         = "ALL"
  log_destination_type = "cloud-watch-logs"
  log_destination      = aws_cloudwatch_log_group.flow.arn
  iam_role_arn         = aws_iam_role.flow.arn
}

# New VPC only. Workloads use explicitly scoped groups.
resource "aws_default_security_group" "closed" {
  vpc_id = aws_vpc.workload.id
  tags   = { Name = "default-deny" }
}
