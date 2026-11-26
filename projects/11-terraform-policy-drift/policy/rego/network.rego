package main

import data.lib
import rego.v1

deny contains msg if {
	some rc in lib.changes
	rc.type == "azurerm_network_security_rule"
	lib.rule_is_open(rc.change.after)
	msg := sprintf("AZ-NSG-001 %s: management port open to the internet", [rc.address])
}

deny contains msg if {
	some rc in lib.changes
	rc.type == "azurerm_network_security_group"
	some r in rc.change.after.security_rule
	lib.rule_is_open(r)
	msg := sprintf("AZ-NSG-001 %s: rule '%s' opens a management port to the internet", [rc.address, r.name])
}
