output "transit_gateway_id" {
  value = aws_ec2_transit_gateway.this.id
}

output "dx_gateway_id" {
  value = aws_dx_gateway.this.id
}

output "workload_vpc_id" {
  value = aws_vpc.workload.id
}
