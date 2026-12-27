subscription_id = "00000000-0000-0000-0000-00000000f001"
customer_code   = "fabrikam"
environment     = "prod"
address_space   = ["10.51.0.0/22"]
owner           = "fabrikam-it"
cost_centre     = "CC-2001"

subnets = {
  "snet-app"  = "10.51.0.0/24"
  "snet-data" = "10.51.1.0/24"
  "snet-pe"   = "10.51.2.0/25"
  "snet-mgmt" = "10.51.2.128/26"
}
