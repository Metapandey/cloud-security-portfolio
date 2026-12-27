subscription_id = "00000000-0000-0000-0000-00000000c001"
customer_code   = "contoso"
environment     = "prod"
address_space   = ["10.50.0.0/22"]
owner           = "platform-team"
cost_centre     = "CC-1001"

subnets = {
  "snet-app"  = "10.50.0.0/24"
  "snet-data" = "10.50.1.0/24"
  "snet-pe"   = "10.50.2.0/25"
  "snet-mgmt" = "10.50.2.128/26"
}
