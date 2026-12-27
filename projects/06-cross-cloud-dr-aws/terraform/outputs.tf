output "autoscaling_group_name" {
  description = "Scale this group up during a failover."
  value       = aws_autoscaling_group.app.name
}

output "target_group_arn" {
  value = aws_lb_target_group.app.arn
}

output "load_balancer_dns_name" {
  value = aws_lb.app.dns_name
}

output "database_endpoint" {
  description = "Use this as the subscriber address when you create the replication subscription."
  value       = aws_db_instance.dr.address
}

output "vpn_tunnel1_address" {
  value = aws_vpn_connection.primary.tunnel1_address
}

output "vpn_tunnel2_address" {
  value = aws_vpn_connection.primary.tunnel2_address
}

output "health_check_id" {
  value = aws_route53_health_check.primary.id
}
