# No real credentials or infrastructure. Each run uses the mock provider and plan only.
mock_provider "aws" {
  mock_data "aws_availability_zones" {
    defaults = { names = ["eu-west-1a", "eu-west-1b"] }
  }
  mock_data "aws_route53_zone" {
    defaults = { zone_id = "Z0000000000000000000" }
  }
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }
}

variables {
  name_prefix           = "example"
  environment           = "dev"
  primary_site_cidr     = "10.10.0.0/16"
  primary_vpn_public_ip = "203.0.113.10"
  primary_public_ip     = "203.0.113.20"
  app_ami_id            = "ami-00000000000000000"
  private_zone_name     = "example.com"
  route53_zone_id       = "Z0000000000000000000"
  record_name           = "app.example.com"
  acm_certificate_arn   = "arn:aws:acm:eu-west-1:000000000000:certificate/00000000-0000-0000-0000-000000000000"
}

run "private_defaults" {
  command = plan
  assert {
    condition     = data.aws_route53_zone.clients.private_zone
    error_message = "Resolve only private hosted zones."
  }
  assert {
    condition     = aws_lb.app.internal && length(aws_vpc_security_group_ingress_rule.alb_https) == 0
    error_message = "Recovery ingress must start internal and closed."
  }
  assert {
    condition     = aws_db_instance.dr.performance_insights_enabled && aws_db_instance.dr.performance_insights_retention_period == 7 && aws_db_instance.dr.database_insights_mode == "standard"
    error_message = "Use the included seven days of Standard monitoring."
  }
}

run "limited_clients" {
  command = plan
  variables {
    approved_https_sources = ["10.10.1.0/24"]
  }
  assert {
    condition     = aws_vpc_security_group_ingress_rule.alb_https["10.10.1.0/24"].from_port == 443 && aws_vpc_security_group_ingress_rule.alb_https["10.10.1.0/24"].to_port == 443
    error_message = "Only HTTPS should be reachable by approved clients."
  }
}

run "reject_public_source" {
  command = plan
  variables {
    approved_https_sources = ["203.0.113.0/24"]
  }
  expect_failures = [var.approved_https_sources]
}

run "reject_unapproved_zone" {
  command = plan
  override_data {
    target = data.aws_route53_zone.clients
    values = { zone_id = "Z9999999999999999999" }
  }
  expect_failures = [data.aws_route53_zone.clients]
}
