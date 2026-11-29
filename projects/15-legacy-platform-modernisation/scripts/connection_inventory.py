#!/usr/bin/env python3
"""Plan the reconnection of every client that talks to the old SQL Server.

Usage: connection_inventory.py CONNECTIONS.csv TARGET.json
Exit code 1 when any blocker is found.
"""
import sys

from modlib import load_csv, load_json, report


def check(rows, target):
    findings = []
    old = {s.lower() for s in target["old_servers"]}
    for row in rows:
        app, driver, server = row["application"], row["driver"].strip().lower(), row["server"].strip()
        if not row["owner"].strip():
            findings.append(("BLOCKER", app, "no owner, find one before the old server is switched off"))
        if driver in ("sql server",) or driver.startswith("sql server native client") or driver.startswith("sqlncli"):
            findings.append(("BLOCKER", app, f"driver '{row['driver']}' is not supported with {target['target_version']}, move to ODBC Driver 18 or MSOLEDBSQL"))
        if driver.startswith("odbc driver 18") and row["encrypt"].strip().lower() == "default":
            findings.append(("WARN", app, "ODBC Driver 18 encrypts by default: the new server needs a trusted certificate, test before cutover"))
        if server.lower() in old or server.replace(".", "").isdigit():
            findings.append(("WARN", app, f"points at {server}, change it to {target['new_alias']}"))
        elif server.lower() == target["new_alias"]:
            findings.append(("INFO", app, "already uses the alias"))
    return findings


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    rows, target = load_csv(argv[1]), load_json(argv[2])
    return report(check(rows, target), f"Connection plan ({len(rows)} clients)")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
