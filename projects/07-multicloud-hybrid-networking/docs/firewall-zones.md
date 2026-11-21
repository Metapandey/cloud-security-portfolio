# Firewall zones

Cross-cloud traffic passes through inspection before it reaches a workload. Zones are named by trust, not by cloud.

| Zone | Contains | Can reach | Cannot reach |
|---|---|---|---|
| Transit | Colocation router, circuit endpoints | Inspection tier only | Workloads directly |
| Inspection | Azure Firewall in the hub, equivalent firewalls or network ACLs in AWS and Google Cloud | Workload zones by allow rule | Anything not on an allow rule |
| Shared services | DNS forwarders, directory, logging collectors | Workload zones | Internet by default |
| Workload, prod | Application subnets | Shared services, named peers in other clouds | Other clouds' non-prod |
| Workload, non-prod | Test subnets | Shared services | Prod in any cloud |
| Management | Jump hosts, admin endpoints | Everything over approved ports, with logging | Internet |

Rules of thumb used in the build:

- Default deny between zones, with each allow rule naming source, destination, port and an owner.
- In Azure, route spoke traffic to the firewall with user defined routes. Do not rely on peering alone.
- In AWS, the transit gateway route tables keep on-premises and workload routes apart (see `aws/main.tf`). Add a security group or network firewall for inspection where needed.
- In Google Cloud, firewall rules allow only the remote ranges in `gcp/main.tf`, and rule logging is on.
- Every deny is logged and sent to the central workspace.

## Central logging

| Source | Destination |
|---|---|
| Azure circuit and gateway metrics and logs | Log Analytics (diagnostic settings in `azure/main.bicep`) |
| Azure NSG flow logs and firewall logs | Log Analytics |
| AWS VPC flow logs | CloudWatch Logs (`aws/main.tf`), forward to the central workspace with your chosen connector |
| Google Cloud subnet flow logs and firewall logs | Cloud Logging (`gcp/main.tf`), forward to the central workspace |
| Colocation router logs | Syslog collector, then the central workspace |

The AWS and Google forwarding step is not built here because the connector choice depends on the SIEM you run.
