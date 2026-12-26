#!/usr/bin/env python3
"""Pre-migration readiness check for domain controllers.

Usage: dc_readiness.py INVENTORY.csv TARGET.json NOW_ISO

NOW_ISO fixes the clock (for example 2026-11-29T06:00:00Z) so the output repeats.
Exit code 1 when any blocker is found, 0 otherwise.
"""
import sys
from collections import Counter
from datetime import timedelta

from dclib import ROLES, load_csv, load_json, os_year, parse_time, report, split_roles, unread, yes


def check(inventory, target, now):
    findings = []
    min_year = target["min_os_year"]
    max_age = timedelta(hours=target["max_hours_since_replication"])
    planned = {dc["name"]: dc for dc in target["planned_dcs"]}

    for dc in inventory:
        name, year = dc["name"], os_year(dc["os"])
        if year and year <= 2012:
            findings.append(("WARN", name, f"{dc['os']} is out of vendor support, migrate before anything else"))
        if year and year < min_year:
            findings.append(("INFO", name, f"{dc['os']} is below the target OS {min_year}, plan to demote"))
        if dc["sysvol_repl"].strip().upper() == "FRS":
            findings.append(("BLOCKER", name, "SYSVOL still replicates with FRS, migrate to DFSR before adding new DCs"))
        missing = unread(dc)
        if missing:
            findings.append(("BLOCKER", name, f"could not read {' and '.join(missing)}, so its state is unknown"))
        failures = int(dc["repl_failures"] or 0)
        age = now - parse_time(dc["last_repl_success"])
        if failures:
            findings.append(("BLOCKER", name, f"{failures} replication failure(s), fix before any change"))
        if age > max_age and "replication" not in missing:
            hours = int(age.total_seconds() // 3600)
            findings.append(("BLOCKER", name, f"last successful replication {hours} hours ago, limit is {target['max_hours_since_replication']}"))
        if yes(dc["dhcp_server"]):
            findings.append(("WARN", name, f"DHCP runs on this DC, export scopes and move to {target['dhcp_target']}"))
        if dc["other_roles"].strip():
            findings.append(("WARN", name, f"also hosts: {dc['other_roles']}, move it before demotion"))
        roles = split_roles(dc["fsmo_roles"])
        if roles:
            findings.append(("INFO", name, "holds " + ", ".join(roles)))

    held = [r for dc in inventory for r in split_roles(dc["fsmo_roles"])]
    for role in ROLES:
        count = held.count(role)
        if count != 1:
            findings.append(("BLOCKER", "forest", f"{role} found on {count} DCs, expected exactly 1"))
        if role not in target["fsmo_targets"]:
            findings.append(("BLOCKER", "plan", f"no target DC set for {role}"))
        elif target["fsmo_targets"][role] not in planned:
            findings.append(("BLOCKER", "plan", f"{role} target {target['fsmo_targets'][role]} is not a planned DC"))

    for dc in planned.values():
        if os_year(dc["os"]) < min_year:
            findings.append(("BLOCKER", dc["name"], f"planned OS {dc['os']} is below the target {min_year}"))

    per_site = Counter(dc["site"] for dc in planned.values())
    for site in target["sites"]:
        if per_site[site["name"]] < site["min_dcs"]:
            findings.append(("BLOCKER", site["name"], f"{per_site[site['name']]} planned DC(s), site needs {site['min_dcs']}"))

    infra = target["fsmo_targets"].get("Infrastructure master")
    if infra in planned and not planned[infra]["global_catalog"] and not all(d["global_catalog"] for d in planned.values()):
        findings.append(("WARN", infra, "Infrastructure master should not be a global catalog unless every DC is one"))

    for site in target["sites"]:
        if not any(dc["dns"] for dc in planned.values() if dc["site"] == site["name"]):
            findings.append(("WARN", site["name"], "no planned DC runs DNS in this site"))
    return findings


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 2
    inventory = load_csv(argv[1])
    target = load_json(argv[2])
    findings = check(inventory, target, parse_time(argv[3]))
    code = report(findings, f"DC readiness for {target['domain']} ({len(inventory)} DCs)")
    print()
    print("FSMO plan")
    for role in ROLES:
        current = next((dc["name"] for dc in inventory if role in split_roles(dc["fsmo_roles"])), "none")
        print(f"  {role:<22} {current} -> {target['fsmo_targets'].get(role, '?')}")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
