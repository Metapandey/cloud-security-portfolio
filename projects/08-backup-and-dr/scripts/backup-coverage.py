#!/usr/bin/env python3
"""Compare an asset inventory with what is actually protected.

Usage: backup-coverage.py inventory.csv protected.csv retention-tiers.json [as-of ISO time]

Reports assets that are unprotected, on the wrong tier, past their RPO,
or without a restore test in the last 90 days. Exit code 1 if any finding.
The as-of time defaults to the current UTC time. Use it to make runs repeatable.
"""
import csv
import json
import sys
from datetime import datetime, timedelta, timezone

RESTORE_TEST_MAX_DAYS = 90


def ts(value):
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def main():
    if len(sys.argv) not in (4, 5):
        print(__doc__)
        return 2
    inv = list(csv.DictReader(open(sys.argv[1], encoding="utf-8")))
    prot = {r["asset"]: r for r in csv.DictReader(open(sys.argv[2], encoding="utf-8"))}
    tiers = {t["name"]: t for t in json.load(open(sys.argv[3], encoding="utf-8"))["tiers"]}
    now = ts(sys.argv[4]) if len(sys.argv) == 5 else datetime.now(timezone.utc)

    findings = []
    for a in inv:
        name, tier = a["asset"], a["tier"]
        if tier not in tiers:
            findings.append((name, f"inventory names unknown tier '{tier}'"))
            continue
        p = prot.get(name)
        if p is None:
            findings.append((name, "NOT PROTECTED"))
            continue
        if p["tier_applied"] != tier:
            findings.append((name, f"tier mismatch: inventory says {tier}, backup uses {p['tier_applied']}"))
        last = ts(p["last_successful_backup_utc"])
        limit = timedelta(hours=tiers[tier]["rpoHours"])
        if last is None or now - last > limit:
            findings.append((name, f"last good backup is older than the {tiers[tier]['rpoHours']}h RPO"))
        test = ts(p["last_restore_test_utc"])
        if test is None:
            findings.append((name, "no restore test on record"))
        elif now - test > timedelta(days=RESTORE_TEST_MAX_DAYS):
            findings.append((name, f"last restore test is over {RESTORE_TEST_MAX_DAYS} days old"))

    for name, msg in findings:
        print(f"{name}: {msg}")
    print(f"{len(inv)} assets checked, {len(findings)} findings")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
