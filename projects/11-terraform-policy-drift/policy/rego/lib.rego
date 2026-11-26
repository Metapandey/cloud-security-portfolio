package lib

import rego.v1

# Resource changes that create or update something (deletes are handled by the delete rule).
changes contains rc if {
	some rc in input.resource_changes
	some action in rc.change.actions
	action in {"create", "update"}
}

open_sources := {"*", "0.0.0.0/0", "internet", "any"}

mgmt_ports := {22, 3389}

port_hits(spec) if spec == "*"

port_hits(spec) if {
	contains(spec, "-")
	parts := split(spec, "-")
	some p in mgmt_ports
	to_number(parts[0]) <= p
	p <= to_number(parts[1])
}

port_hits(spec) if {
	not contains(spec, "-")
	spec != "*"
	to_number(spec) in mgmt_ports
}

rule_is_open(r) if {
	lower(r.direction) == "inbound"
	lower(r.access) == "allow"
	lower(r.source_address_prefix) in open_sources
	port_hits(r.destination_port_range)
}
