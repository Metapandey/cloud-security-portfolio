#!/usr/bin/env python3
"""Summarise drift from a refresh-only plan and rank it by risk.

Produce the input with:
  terraform plan -refresh-only -out drift.tfplan
  terraform show -json drift.tfplan > drift.json

Usage: drift_report.py drift.json [--markdown]

Exit code 0 when there is no drift, 2 when there is drift (same meaning as
terraform plan -detailed-exitcode). The report never changes anything: a person
decides for each item whether to adopt the change into code or revert it.
"""
import argparse
import json
import sys

# Attributes whose change weakens security. Drift on these is HIGH.
SENSITIVE = {
    "public_network_access_enabled", "allow_nested_items_to_be_public", "https_traffic_only_enabled",
    "min_tls_version", "security_rule", "network_rules", "network_acls", "purge_protection_enabled",
    "shared_access_key_enabled", "access_policy", "ip_rules", "firewall_rule",
}


def changed_keys(before, after):
    before, after = before or {}, after or {}
    return sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))


def classify(item):
    actions = item["change"]["actions"]
    if actions == ["delete"]:
        return "HIGH", ["resource deleted outside Terraform"]
    keys = changed_keys(item["change"].get("before"), item["change"].get("after"))
    level = "HIGH" if any(k in SENSITIVE for k in keys) else "LOW" if keys == ["tags"] else "MEDIUM"
    return level, keys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("drift")
    ap.add_argument("--markdown", action="store_true")
    a = ap.parse_args()
    data = json.load(open(a.drift, encoding="utf-8"))
    items = data.get("resource_drift") or []
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    rows = sorted(((*classify(i), i["address"]) for i in items), key=lambda r: (order[r[0]], r[2]))

    if a.markdown:
        print("| Risk | Resource | Changed outside code | Decision (adopt or revert) |\n|---|---|---|---|")
        for level, keys, addr in rows:
            print(f"| {level} | `{addr}` | {', '.join(keys)} | |")
    else:
        for level, keys, addr in rows:
            print(f"{level:<6} {addr}: {', '.join(keys)}")
    counts = {k: sum(1 for r in rows if r[0] == k) for k in order}
    print(f"{len(rows)} drifted resources: {counts['HIGH']} high, {counts['MEDIUM']} medium, {counts['LOW']} low")
    return 2 if rows else 0


if __name__ == "__main__":
    sys.exit(main())
