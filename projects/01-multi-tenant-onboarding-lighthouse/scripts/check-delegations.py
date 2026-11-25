#!/usr/bin/env python3
"""Compare the customers you expect to manage with what Azure Lighthouse actually delegates.

Run from the provider tenant:
  az account list --all -o json > accounts.json
  python3 check-delegations.py expected-customers.csv accounts.json <provider-tenant-id>

Reports expected subscriptions that are missing or disabled, and delegated
subscriptions that are not on the customer list. Exit code 1 if anything is found.
"""
import csv
import json
import sys


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        return 2
    expected = {r["subscription_id"].lower(): r for r in csv.DictReader(open(sys.argv[1], encoding="utf-8"))}
    accounts = json.load(open(sys.argv[2], encoding="utf-8"))
    provider = sys.argv[3].lower()

    delegated = {}
    for a in accounts:
        managers = {m["tenantId"].lower() for m in a.get("managedByTenants") or []}
        if provider in managers:
            delegated[a["id"].lower()] = a

    findings = []
    for sub, row in expected.items():
        acct = delegated.get(sub)
        if acct is None:
            findings.append(f"MISSING   {row['customer']} ({sub}): not delegated, onboarding incomplete or offer removed")
        elif acct.get("state") != "Enabled":
            findings.append(f"DISABLED  {row['customer']} ({sub}): subscription state is {acct.get('state')}")
    for sub, acct in delegated.items():
        if sub not in expected:
            findings.append(f"UNLISTED  {acct.get('name')} ({sub}): delegated but not on the customer list")

    ok = len([s for s in expected if s in delegated and delegated[s].get("state") == "Enabled"])
    for f in findings:
        print(f)
    print(f"{ok} of {len(expected)} expected customers delegated and enabled, {len(findings)} findings")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
