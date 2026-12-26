#!/usr/bin/env python3
"""Post-cutover check: are the roles where the plan says, and is anything old still running?

Usage: post_cutover_check.py INVENTORY.csv TARGET.json NOW_ISO
Exit code 1 when any blocker is found, 0 otherwise.
"""
import sys
from datetime import timedelta

from dclib import ROLES, load_csv, load_json, os_year, parse_time, report, split_roles, unread, yes


def check(inventory, target, now):
    findings = []
    min_year = target["min_os_year"]
    max_age = timedelta(hours=target["max_hours_since_replication"])
    holders = {}
    for dc in inventory:
        for role in split_roles(dc["fsmo_roles"]):
            holders.setdefault(role, []).append(dc["name"])
    for role in ROLES:
        got, want = holders.get(role, []), target["fsmo_targets"][role]
        if got != [want]:
            findings.append(("BLOCKER", "forest", f"{role} is on {got or 'nobody'}, plan says {want}"))

    for dc in inventory:
        name, new = dc["name"], os_year(dc["os"]) >= min_year
        if dc["sysvol_repl"].strip().upper() != "DFSR":
            findings.append(("BLOCKER", name, "SYSVOL is not on DFSR"))
        missing = unread(dc)
        if missing:
            findings.append(("BLOCKER", name, f"could not read {' and '.join(missing)}, so its state is unknown"))
        if int(dc["repl_failures"] or 0):
            findings.append(("BLOCKER", name, "replication failures present"))
        if "replication" not in missing and now - parse_time(dc["last_repl_success"]) > max_age:
            findings.append(("BLOCKER", name, "replication is stale"))
        if not new:
            roles = split_roles(dc["fsmo_roles"])
            if roles or yes(dc["dhcp_server"]) or dc["other_roles"].strip():
                findings.append(("BLOCKER", name, "old DC still holds a role or service, move it first"))
            else:
                findings.append(("WARN", name, f"{dc['os']} kept for the rollback window with no roles, demote when the window ends"))

    for site in target["sites"]:
        live = [d for d in inventory if d["site"] == site["name"] and os_year(d["os"]) >= min_year]
        dns = [d for d in live if yes(d["dns_server"])]
        if len(live) < site["min_dcs"]:
            findings.append(("BLOCKER", site["name"], f"{len(live)} DC(s) on the target OS, site needs {site['min_dcs']}"))
        if not dns:
            findings.append(("BLOCKER", site["name"], "no DNS server on the target OS in this site"))

    oldest = min(os_year(dc["os"]) for dc in inventory)
    if oldest >= min_year:
        findings.append(("INFO", "forest", "all DCs on the target OS, the functional level can be raised as a separate change"))
    else:
        findings.append(("INFO", "forest", f"oldest DC is {oldest}, leave the functional level where it is"))
    return findings


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 2
    inventory, target = load_csv(argv[1]), load_json(argv[2])
    return report(check(inventory, target, parse_time(argv[3])), f"Post-cutover check for {target['domain']}")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
