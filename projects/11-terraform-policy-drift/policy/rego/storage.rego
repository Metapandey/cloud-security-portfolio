package main

import data.lib
import rego.v1

deny contains msg if {
	some rc in lib.changes
	rc.type == "azurerm_storage_account"
	rc.change.after.https_traffic_only_enabled == false
	msg := sprintf("AZ-STG-001 %s: HTTPS only is turned off", [rc.address])
}

deny contains msg if {
	some rc in lib.changes
	rc.type == "azurerm_storage_account"
	tls := rc.change.after.min_tls_version
	not tls in {"TLS1_2", "TLS1_3"}
	msg := sprintf("AZ-STG-002 %s: min_tls_version is %s", [rc.address, tls])
}

deny contains msg if {
	some rc in lib.changes
	rc.type == "azurerm_storage_account"
	rc.change.after.allow_nested_items_to_be_public == true
	msg := sprintf("AZ-STG-003 %s: public blob access is allowed", [rc.address])
}

deny contains msg if {
	some rc in lib.changes
	rc.type == "azurerm_storage_account"
	rc.change.after.tags.environment == "prod"
	rc.change.after.public_network_access_enabled == true
	msg := sprintf("AZ-STG-004 %s: production storage is reachable from public networks", [rc.address])
}
