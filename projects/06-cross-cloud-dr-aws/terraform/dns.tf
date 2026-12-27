# Never publish the internal recovery endpoint in a public hosted zone.
data "aws_route53_zone" "clients" {
  name         = var.private_zone_name
  private_zone = true

  lifecycle {
    postcondition {
      condition     = self.zone_id == var.route53_zone_id
      error_message = "The private zone does not match the approved hosted zone ID."
    }
  }
}

# DNS failover. Users always connect to record_name. While the primary passes its health
# check, the name points at the primary. When the check fails, Route 53 answers with the
# load balancer in AWS instead.

resource "aws_route53_health_check" "primary" {
  ip_address        = var.primary_public_ip
  port              = 443
  type              = "HTTPS"
  resource_path     = var.health_check_path
  request_interval  = 30
  failure_threshold = 3
  measure_latency   = false

  tags = { Name = "hc-${local.name}-primary" }
}

resource "aws_route53_record" "primary" {
  zone_id         = data.aws_route53_zone.clients.zone_id
  name            = var.record_name
  type            = "A"
  ttl             = 60
  records         = [var.primary_public_ip]
  set_identifier  = "primary"
  health_check_id = aws_route53_health_check.primary.id

  failover_routing_policy {
    type = "PRIMARY"
  }
}

resource "aws_route53_record" "secondary" {
  zone_id        = data.aws_route53_zone.clients.zone_id
  name           = var.record_name
  type           = "A"
  set_identifier = "secondary"

  alias {
    name                   = aws_lb.app.dns_name
    zone_id                = aws_lb.app.zone_id
    evaluate_target_health = true
  }

  failover_routing_policy {
    type = "SECONDARY"
  }
}
