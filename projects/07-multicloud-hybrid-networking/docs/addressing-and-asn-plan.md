# Addressing and ASN plan

All values are synthetic. The machine readable copy is `plan/addressing.json`. Run `python3 scripts/validate-addressing.py plan/addressing.json` before you order any circuit.

| Site | Range | ASN | Notes |
|---|---|---|---|
| On-premises | 10.0.0.0/16 | 65010 | Colocation router and data centre |
| Azure hub | 10.10.0.0/20 | 12076 | Microsoft edge ASN on the circuit |
| Azure spoke, prod | 10.10.16.0/20 | 12076 | Reached through the hub |
| AWS workload | 10.20.0.0/16 | 64512 (transit gateway), 64513 (Direct Connect gateway) | The two Amazon side ASNs must differ |
| Google Cloud workload | 10.30.0.0/16 | 16550 | Fixed value for Partner Interconnect |
| ExpressRoute links | 198.51.100.0/30, 198.51.100.4/30 | n/a | Documentation range, two /30 links |
| Direct Connect transit VIF | 198.51.100.8/30 | n/a | Documentation range |
| Google attachment link | 169.254.10.0/29 | n/a | Link local, assigned by Google |

Rules used:

1. No two sites share a range, now or in the planned growth space. Overlap is the most common reason these projects stall.
2. Each site gets a block that can be summarised. Fewer, larger routes keep within the limits (for example the Direct Connect gateway allowed prefix limit and the ExpressRoute route limit) and make filters short.
3. Link ranges come from a separate pool, so they never collide with workload space.
4. Private ASNs are used only for the customer side. Cloud side ASNs are the fixed or chosen values above.
