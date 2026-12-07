#!/usr/bin/env python3
"""Plan the move from permanent active roles to eligible roles, one administrator at a time.

Usage: conversion_plan.py CATALOG ACCOUNTS SETTINGS --assignments A.json [B.json ...]
                          [--today 2026-11-25] [--emit DIR]
Prints one row per permanent active assignment (break-glass accounts are left alone).

Status values:
  READY    prerequisites met, a second person can still do the job, settings exist
  BLOCKED  the account is not ready (not a dedicated admin account, or no phishing-resistant method for tier 0)
  HOLD     converting now could strand the role (settings missing, approvers are only this person, or no other holder)
  REPLACE  a workload identity cannot be made eligible, replace its role with a narrower permission

Order: tier 2 first, then tier 1, then tier 0, one person per slot. Do one READY row, activate the role
once, then remove the active assignment, then take the next row.

--emit DIR writes one eligibility request per READY row (Graph body for Entra roles, ARM body for Azure
roles) with a placeholder object ID that you must replace. Nothing is sent anywhere.
"""
import argparse
import json
import os
import re

from pimlib import (catalog_roles, load_json, load_many, print_table, role_key, role_label, today_or)

TIER_ORDER = {"tier2": 1, "tier1": 2, "tier0": 3}


def plan(catalog, accounts, settings, assignments):
    roles = {role_key({"plane": r["plane"], "role": r["name"], "scope": r["scope"]}): r for r in catalog_roles(catalog)}
    acct = {a["upn"]: a for a in accounts}
    by_set = {role_key(s): s for s in settings}
    bg = catalog["break_glass"]["prefix"]
    pr = set(catalog["phishing_resistant_methods"])
    rows = []
    for a in assignments:
        role = roles.get(role_key(a))
        if not role or a["assignmentType"] != "active" or not a["permanent"] or a["principal"].startswith(bg):
            continue
        who = a["principal"]
        status, note = "READY", f"eligible for {role['max_eligibility_days']} days, then renew through the review"
        if a["principalType"] == "servicePrincipal":
            status, note = "REPLACE", "workload identity: use the narrowest permission, see project 23"
        else:
            info = acct.get(who)
            if a["principalType"] == "user":
                if not info or info["kind"] != "admin" or not info["cloudOnly"] or info["hasMailbox"]:
                    status, note = "BLOCKED", "not a dedicated cloud-only admin account"
                elif role["tier"] == "tier0" and not (set(info["methods"]) & pr):
                    status, note = "BLOCKED", "no phishing-resistant method registered"
            if status == "READY":
                s = by_set.get(role_key(a))
                others = {b["principal"] for b in assignments
                          if role_key(b) == role_key(a) and b["principal"] != who and not b["principal"].startswith(bg)
                          and b["principalType"] != "servicePrincipal"}
                if not s:
                    status, note = "HOLD", "role settings are not in the export, nobody knows how activation behaves"
                elif role["require_approval"] and not [x for x in s["approvers"] if x != who]:
                    status, note = "HOLD", "the only approver is this person"
                elif not others:
                    status, note = "HOLD", "only holder of this role, make a second person eligible first"
        rows.append({"a": a, "role": role, "status": status, "note": note})
    rows.sort(key=lambda r: (TIER_ORDER[r["role"]["tier"]], r["a"]["principal"], r["a"]["role"]))
    n = 0
    for r in rows:
        if r["status"] == "READY":
            n += 1
            r["order"] = n
        else:
            r["order"] = None
    return rows


def emit(rows, directory, today):
    os.makedirs(directory, exist_ok=True)
    start = f"{today.isoformat()}T00:00:00Z"
    for r in rows:
        if r["status"] != "READY":
            continue
        a, role = r["a"], r["role"]
        placeholder = f"<object id of {a['principal']}>"
        duration = f"P{role['max_eligibility_days']}D"
        just = f"Convert permanent active {a['role']} to eligible, change record to be added"
        if a["plane"] == "entra":
            body = {"action": "adminAssign", "justification": just, "roleDefinitionId": role["id"], "directoryScopeId": "/",
                    "principalId": placeholder,
                    "scheduleInfo": {"startDateTime": start, "expiration": {"type": "afterDuration", "duration": duration}}}
        else:
            body = {"properties": {"principalId": placeholder, "requestType": "AdminAssign", "justification": just,
                                   "roleDefinitionId": f"{a['scope']}/providers/Microsoft.Authorization/roleDefinitions/{role['id']}",
                                   "scheduleInfo": {"startDateTime": start, "expiration": {"type": "AfterDuration", "duration": duration}}}}
        slug = re.sub(r"[^a-z0-9]+", "-", f"{r['order']:02d}-{a['plane']}-{a['role']}-{a['principal'].split('@')[0]}".lower()).strip("-")
        with open(os.path.join(directory, slug + ".json"), "w", encoding="utf-8") as fh:
            json.dump(body, fh, indent=2)
            fh.write("\n")


def main():
    ap = argparse.ArgumentParser()
    for name in ("catalog", "accounts", "settings"):
        ap.add_argument(name)
    ap.add_argument("--assignments", nargs="+", required=True)
    ap.add_argument("--today")
    ap.add_argument("--emit")
    args = ap.parse_args()
    rows = plan(load_json(args.catalog), load_json(args.accounts), load_json(args.settings),
                load_many(args.assignments))
    if not rows:
        print("No permanent active assignments to convert.")
        return 0
    print_table([(r["order"] or "-", r["role"]["tier"], r["a"]["principal"], role_label(r["a"]), r["status"], r["note"])
                 for r in rows], ["ORDER", "TIER", "PRINCIPAL", "ROLE", "STATUS", "NOTE"])
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("READY", "BLOCKED", "HOLD", "REPLACE")}
    print("\n" + ", ".join(f"{n} {s.lower()}" for s, n in counts.items() if n))
    if args.emit:
        emit(rows, args.emit, today_or(args.today))
        print(f"wrote {counts['READY']} request file(s) to {args.emit}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
