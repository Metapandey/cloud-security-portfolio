#!/usr/bin/env python3
"""Audit Google Cloud VPC firewall rules against the network baseline.

Usage:
  gcp_firewall_audit.py FIREWALL_RULES.json BASELINE.json

FIREWALL_RULES.json is the output of: gcloud compute firewall-rules list --format=json
Disabled rules are skipped and counted.

Checks
  FW-01  Allow rule open to the internet on a sensitive port, or on all ports
  FW-02  Any enabled rule on the default network
  FW-03  Rule with logging turned off
  FW-04  Allow rule with no target tag or target service account, so it hits every instance
  FW-05  Allow rule open to the internet on a port that is not on the public list
  NET-01 Network with no egress deny rule, so workloads can reach any destination

Exit code 0 when clean, 1 when any finding is reported, 2 on bad usage.
"""
import sys

from gcplib import finding, load_json, print_findings, severity_counts, sort_findings

PUBLIC_RANGES = {"0.0.0.0/0", "::/0"}


def port_set(allowed):
    """Return (all_ports, ports) for a list of allowed or denied entries."""
    ports = set()
    for entry in allowed:
        proto = entry.get("IPProtocol", "").lower()
        if proto == "all":
            return True, set()
        if proto not in ("tcp", "udp"):
            continue
        listed = entry.get("ports")
        if not listed:
            return True, set()
        for item in listed:
            if "-" in item:
                low, high = item.split("-", 1)
                ports.update(range(int(low), int(high) + 1))
            else:
                ports.add(int(item))
    return False, ports


def network_name(rule):
    return rule["network"].rstrip("/").split("/")[-1]


def audit(rules, base):
    cfg = base["network"]
    sensitive = set(cfg["sensitivePorts"])
    public_ok = set(cfg["allowedPublicIngressPorts"])
    out, networks, with_egress_deny = [], set(), set()
    skipped = 0

    for rule in rules:
        if rule.get("disabled"):
            skipped += 1
            continue
        name, net = rule["name"], network_name(rule)
        networks.add(net)
        direction = rule.get("direction", "INGRESS")

        if direction == "EGRESS" and rule.get("denied") and "0.0.0.0/0" in rule.get("destinationRanges", []):
            all_ports, _ = port_set(rule["denied"])
            if all_ports:
                with_egress_deny.add(net)

        if cfg["forbidDefaultNetwork"] and net == "default":
            out.append(finding("FW-02", "HIGH", name, "rule lives on the default network", "Build a custom VPC, move workloads, delete the default network."))

        if cfg["requireFirewallLogging"] and not rule.get("logConfig", {}).get("enable"):
            out.append(finding("FW-03", "LOW", name, "firewall logging is off", "Enable logging with metadata included so Logging can show who was allowed or denied."))

        if direction != "INGRESS" or not rule.get("allowed"):
            continue

        if not rule.get("targetTags") and not rule.get("targetServiceAccounts"):
            out.append(finding("FW-04", "LOW", name, "applies to every instance in the network", "Target a service account so the rule follows the workload identity."))

        if PUBLIC_RANGES & set(rule.get("sourceRanges", [])):
            all_ports, ports = port_set(rule["allowed"])
            if all_ports:
                out.append(finding("FW-01", "CRITICAL", name, "open to the internet on all ports", "Delete the rule or restrict the source range and ports."))
                continue
            hit = sorted(ports & sensitive)
            if hit:
                out.append(finding("FW-01", "CRITICAL", name, f"open to the internet on sensitive port(s) {', '.join(map(str, hit))}", "Remove the rule. Use IAP TCP forwarding for admin access and private paths for data stores."))
                continue
            extra = sorted(ports - public_ok)
            if extra:
                out.append(finding("FW-05", "MEDIUM", name, f"open to the internet on port(s) {', '.join(map(str, extra))}", "Put the service behind a load balancer with Cloud Armor, or close the port."))

    for net in sorted(networks - with_egress_deny):
        out.append(finding("NET-01", "LOW", net, "no egress deny rule", "Add a logged deny-all egress rule at low priority, then allow only what the tiers need."))
    return sort_findings(out), skipped


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    findings, skipped = audit(load_json(argv[0]), load_json(argv[1]))
    if skipped:
        print(f"{skipped} disabled rule(s) skipped\n")
    if not findings:
        print("OK: firewall rules match the network baseline")
        return 0
    print_findings(findings)
    print(f"\n{len(findings)} findings: {severity_counts(findings)}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
