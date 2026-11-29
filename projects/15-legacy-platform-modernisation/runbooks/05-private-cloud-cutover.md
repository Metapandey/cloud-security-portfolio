# 05. Azure workload to a private cloud with hub and spoke

Scenario: a workload that runs in Azure moves to a private cloud (a customer or provider hosted virtualisation platform) that is built as a hub and spoke network.

## Target network (placeholders)

| Part | Role |
|---|---|
| Hub | Firewall, DNS, VPN or private circuit to Azure and to offices, shared services |
| Spoke per workload | Its own subnets and security rules, peered to the hub only |
| Routes | Spoke default route to the hub firewall, no spoke to spoke traffic unless the firewall allows it |
| Address plan | Non overlapping with Azure and on premises, for example 10.40.0.0/16 for the hub and one /24 per spoke |

## Steps

1. Build the hub and one spoke, connect the hub to Azure with a VPN or private circuit, and test the path with the firewall rules you plan to keep.
2. Replicate the workload (agent based or image based replication, depending on the platform) and let it catch up. Record the data change rate to estimate the final sync.
3. Test cutover in an isolated network first: start the replica, run the application tests, record the time each step takes.
4. Write the cutover plan JSON from the timings and run `python3 scripts/cutover_plan.py`. Fix everything it flags. It shows the minute of each step, the cost of a rollback from that step and the point of no return.
5. Hold a go or no-go review before step one. After the point of no return the old copy is decommissioned, so that step happens only after the rollback window.
6. Run the window with `templates/migration-record.md`, step by step, with the verification of each step recorded.

## Rollback

Every step in the plan has its own rollback and a cost in minutes, so the operator knows at each point how long a return takes. The usual shape is: power off the new copy, start the source, restore DNS and routes, confirm with the owner. Rehearse it once in the test cutover and write down the time it took.
