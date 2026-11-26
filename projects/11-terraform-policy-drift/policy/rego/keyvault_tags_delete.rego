package main

import data.lib
import rego.v1

required_tags := {"owner", "environment", "cost-centre"}

stateful := {"azurerm_storage_account", "azurerm_key_vault", "azurerm_mssql_database", "azurerm_recovery_services_vault"}

deny contains msg if {
	some rc in lib.changes
	rc.type == "azurerm_key_vault"
	not rc.change.after.purge_protection_enabled == true
	msg := sprintf("AZ-KV-001 %s: purge protection is off", [rc.address])
}

deny contains msg if {
	some rc in lib.changes
	tags := object.get(rc.change.after, "tags", null)
	tags != null
	missing := {t | some t in required_tags; not tags[t]}
	count(missing) > 0
	msg := sprintf("AZ-TAG-001 %s: missing tags %v", [rc.address, missing])
}

deny contains msg if {
	some rc in input.resource_changes
	rc.type in stateful
	"delete" in rc.change.actions
	msg := sprintf("AZ-DEL-001 %s: stateful resource would be destroyed or replaced", [rc.address])
}
