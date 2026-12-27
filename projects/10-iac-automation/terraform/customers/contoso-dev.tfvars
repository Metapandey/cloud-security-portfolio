subscription_id = "00000000-0000-0000-0000-00000000c002"
customer_code   = "contoso"
environment     = "dev"
address_space   = ["10.50.4.0/22"]
owner           = "platform-team"
cost_centre     = "CC-1001"

subnets = {
  "snet-app"  = "10.50.4.0/24"
  "snet-data" = "10.50.5.0/24"
  "snet-pe"   = "10.50.6.0/25"
  "snet-mgmt" = "10.50.6.128/26"
}
