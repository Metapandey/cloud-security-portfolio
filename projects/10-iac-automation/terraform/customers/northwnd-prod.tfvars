subscription_id = "00000000-0000-0000-0000-00000000a001"
customer_code   = "northwnd"
environment     = "prod"
address_space   = ["10.52.0.0/22"]
owner           = "northwind-it"
cost_centre     = "CC-3001"

subnets = {
  "snet-app"  = "10.52.0.0/24"
  "snet-data" = "10.52.1.0/24"
  "snet-pe"   = "10.52.2.0/25"
  "snet-mgmt" = "10.52.2.128/26"
}
