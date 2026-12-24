#!/usr/bin/env python3
"""Check a Terraform plan (terraform show -json tfplan) against the rules in policy/rules.md.

Usage: check_plan.py plan.json [--exceptions policy/exceptions.json] [--today YYYY-MM-DD] [--markdown]

Exit code 0 when nothing blocks, 1 when at least one finding is not covered by a valid exception.
--markdown prints a table for a pull request comment.
"""
import argparse
import datetime
import json
import sys

REQUIRED_TAGS = ("owner", "environment", "cost_centre")
STATEFUL = {
    "azurerm_storage_account",
    "azurerm_key_vault",
    "azurerm_mssql_database",
    "azurerm_recovery_services_vault",
}
OPEN_SOURCES = {"*", "0.0.0.0/0", "internet", "any"}
MGMT_PORTS = (22, 3389)


def port_hits(spec):
    """True if a port spec such as '22', '*', '20-25' covers SSH or RDP."""
    spec = str(spec).strip()
    if spec == "*":
        return True
    if "-" in spec:
        lo, hi = (int(x) for x in spec.split("-", 1))
        return any(lo <= p <= hi for p in MGMT_PORTS)
    return spec.isdigit() and int(spec) in MGMT_PORTS


def rule_is_open(rule):
    if str(rule.get("direction", "")).lower() != "inbound" or str(rule.get("access", "")).lower() != "allow":
        return False
    sources = [rule.get("source_address_prefix")] + list(rule.get("source_address_prefixes") or [])
    if not any(str(s).lower() in OPEN_SOURCES for s in sources if s):
        return False
    ports = [rule.get("destination_port_range")] + list(rule.get("destination_port_ranges") or [])
    return any(port_hits(p) for p in ports if p)


def evaluate(plan):
    findings = []
    for rc in plan.get("resource_changes", []):
        addr, rtype = rc["address"], rc["type"]
        actions = rc["change"]["actions"]
        after = rc["change"].get("after") or {}

        if "delete" in actions and rtype in STATEFUL:
            what = "replaced" if "create" in actions else "destroyed"
            findings.append(("AZ-DEL-001", addr, f"stateful resource would be {what}"))
        if actions in (["delete"], ["no-op"], ["read"]):
            continue

        if rtype == "azurerm_storage_account":
            if after.get("https_traffic_only_enabled") is False:
                findings.append(("AZ-STG-001", addr, "HTTPS only is turned off"))
            if after.get("min_tls_version") not in (None, "TLS1_2", "TLS1_3"):
                findings.append(("AZ-STG-002", addr, f"min_tls_version is {after.get('min_tls_version')}"))
            if after.get("allow_nested_items_to_be_public") is True:
                findings.append(("AZ-STG-003", addr, "public blob access is allowed"))
            if (after.get("tags") or {}).get("environment") == "prod" and after.get("public_network_access_enabled") is True:
                findings.append(("AZ-STG-004", addr, "production storage is reachable from public networks"))

        if rtype == "azurerm_network_security_rule" and rule_is_open(after):
            findings.append(("AZ-NSG-001", addr, f"inbound {after.get('destination_port_range')} open to {after.get('source_address_prefix')}"))
        if rtype == "azurerm_network_security_group":
            for r in after.get("security_rule") or []:
                if rule_is_open(r):
                    findings.append(("AZ-NSG-001", addr, f"rule '{r.get('name')}' opens a management port to the internet"))

        if rtype == "azurerm_key_vault" and after.get("purge_protection_enabled") is not True:
            findings.append(("AZ-KV-001", addr, "purge protection is off"))

        # AWS and Google Cloud stacks use provider default tags and labels, which are not in this field.
        if rtype.startswith("azurerm_") and "tags" in after:
            missing = [t for t in REQUIRED_TAGS if t not in (after.get("tags") or {})]
            if missing:
                findings.append(("AZ-TAG-001", addr, "missing tags: " + ", ".join(missing)))
    return findings


def load_exceptions(path, today):
    if not path:
        return {}, []
    data = json.load(open(path, encoding="utf-8"))["exceptions"]
    valid, expired = {}, []
    for e in data:
        key = (e["rule"], e["address"])
        if datetime.date.fromisoformat(e["expires"]) >= today:
            valid[key] = e
        else:
            expired.append(e)
    return valid, expired


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--exceptions")
    ap.add_argument("--today", default=datetime.date.today().isoformat())
    ap.add_argument("--markdown", action="store_true")
    a = ap.parse_args()

    today = datetime.date.fromisoformat(a.today)
    plan = json.load(open(a.plan, encoding="utf-8"))
    findings = evaluate(plan)
    valid, expired = load_exceptions(a.exceptions, today)

    blocking, excepted = [], []
    for f in findings:
        (excepted if (f[0], f[1]) in valid else blocking).append(f)

    if a.markdown:
        print("| Result | Rule | Resource | Detail |\n|---|---|---|---|")
        for r, ad, d in blocking:
            print(f"| BLOCK | {r} | `{ad}` | {d} |")
        for r, ad, d in excepted:
            print(f"| EXCEPTION until {valid[(r, ad)]['expires']} | {r} | `{ad}` | {d} |")
    else:
        for r, ad, d in blocking:
            print(f"BLOCK      {r}  {ad}: {d}")
        for r, ad, d in excepted:
            print(f"EXCEPTION  {r}  {ad}: {d} (until {valid[(r, ad)]['expires']})")
    for e in expired:
        print(f"NOTE: exception for {e['rule']} on {e['address']} expired on {e['expires']} and no longer applies")
    changes = len(plan.get("resource_changes", []))
    print(f"{changes} resource changes checked, {len(blocking)} blocking, {len(excepted)} under exception")
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
