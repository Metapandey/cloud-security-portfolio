#!/usr/bin/env python3
"""Review PIM activation history against the standard.

Usage: activation_review.py CATALOG ACTIVATIONS --assignments A.json [B.json ...] [--today 2026-11-25]
Exit code 1 when any finding is raised. Prints a summary per role first.

Checks:
  AR-01  Activation without a ticket where the standard requires one
  AR-02  Activation outside business hours with no incident ticket
  AR-03  Requested window longer than the standard allows (settings have drifted)
  AR-04  Approved by the person who asked, or approved within two minutes (a rubber stamp, a heuristic)
  AR-05  Justification too short or generic
  AR-06  Same person activated the same role many times (a narrower role or automation may fit better)
  AR-07  Eligible assignment never activated in the history window (a candidate for removal)
"""
import argparse
from collections import defaultdict
from statistics import median

from pimlib import (catalog_roles, finding, load_json, load_many, parse_day, parse_time, print_findings,
                    print_table, role_key, role_label, severity_counts, sort_findings, today_or)


def check(catalog, events, assignments, today):
    out = []
    roles = {role_key({"plane": r["plane"], "role": r["name"], "scope": r["scope"]}): r for r in catalog_roles(catalog)}
    hours = catalog["business_hours_utc"]
    weak = {w.lower() for w in catalog["weak_justifications"]}
    inc = catalog["incident_ticket_prefix"]
    per_pair = defaultdict(list)
    weak_hits = defaultdict(int)
    for e in events:
        role = roles.get(role_key({"plane": e["plane"], "role": e["role"], "scope": scope_of(roles, e)}))
        if not role:
            continue
        label = role_label({"plane": e["plane"], "role": e["role"], "scope": role["scope"]})
        who, when = e["principal"], parse_time(e["time"])
        per_pair[(who, e["plane"], e["role"])].append(e)
        stamp = f"{who} {e['time'][:16].replace('T', ' ')}"
        if role["require_ticket"] and not e["ticket"]:
            out.append(finding("AR-01", "MEDIUM", stamp, f"{label} activated with no ticket", "make the ticket field mandatory and link it to the change"))
        off = when.weekday() not in hours["days"] or not (hours["start"] <= when.hour < hours["end"])
        if off and not str(e["ticket"]).startswith(inc):
            out.append(finding("AR-02", "MEDIUM", stamp, f"{label} activated outside business hours with no {inc} ticket", "ask the owner for the reason and add an alert"))
        if e["requestedHours"] > role["max_activation_hours"]:
            out.append(finding("AR-03", "HIGH", stamp, f"{label} requested {e['requestedHours']}h, standard {role['max_activation_hours']}h", "the role setting has drifted, reapply it"))
        if e["approver"] and e["approver"] == who:
            out.append(finding("AR-04", "HIGH", stamp, f"{label} approved by the requester", "remove the requester from the approver list"))
        elif e["approver"] and e["approvedAfterMinutes"] is not None and e["approvedAfterMinutes"] < 2:
            out.append(finding("AR-04", "LOW", stamp, f"{label} approved after {e['approvedAfterMinutes']} minute(s)", "check the approver read the request"))
        just = e["justification"].strip()
        if len(just) < catalog["min_justification_chars"] or just.lower() in weak:
            weak_hits[(who, label, just)] += 1
    for (who, label, just), n in sorted(weak_hits.items()):
        out.append(finding("AR-05", "LOW", who, f"{label} justification is '{just}' on {n} activation(s)",
                           "ask for the system, the change and the reason"))
    for (who, plane, role_name), rows in sorted(per_pair.items()):
        if len(rows) >= catalog["frequent_activation_count"]:
            out.append(finding("AR-06", "LOW", who, f"{role_name} activated {len(rows)} times", "consider a narrower role or an automated task"))

    if events:
        first = min(parse_day(e["time"]) for e in events)
        window = (today - first).days
        if window >= catalog["unused_eligibility_days"]:
            used = {(e["principal"], e["plane"], e["role"]) for e in events}
            for a in assignments:
                if a["assignmentType"] == "eligible" and a["principalType"] == "user" and (a["principal"], a["plane"], a["role"]) not in used:
                    out.append(finding("AR-07", "LOW", a["principal"], f"eligible {role_label(a)} never activated in {window} days",
                                       "remove it at the next access review"))
    return sort_findings(out)


def scope_of(roles, event):
    """Events carry no scope, so match on plane and role name."""
    for (plane, name, scope) in roles:
        if plane == event["plane"] and name == event["role"]:
            return scope
    return "/"


def summary(catalog, events):
    roles = {role_key({"plane": r["plane"], "role": r["name"], "scope": r["scope"]}): r for r in catalog_roles(catalog)}
    groups = defaultdict(list)
    for e in events:
        groups[(e["plane"], e["role"])].append(e)
    rows = []
    for (plane, name), rows_ in sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        tier = next((r["tier"] for k, r in roles.items() if k[0] == plane and k[1] == name), "?")
        rows.append((name, plane, tier, len(rows_), len({e["principal"] for e in rows_}),
                     f"{median(e['requestedHours'] for e in rows_):g}h", sum(1 for e in rows_ if e["ticket"])))
    print_table(rows, ["ROLE", "PLANE", "TIER", "ACTIVATIONS", "PEOPLE", "MEDIAN WINDOW", "WITH TICKET"])
    print()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog")
    ap.add_argument("activations")
    ap.add_argument("--assignments", nargs="+", required=True)
    ap.add_argument("--today")
    args = ap.parse_args()
    catalog, events = load_json(args.catalog), load_json(args.activations)
    summary(catalog, events)
    findings = check(catalog, events, load_many(args.assignments), today_or(args.today))
    if not findings:
        print("No findings.")
        return 0
    print_findings(findings)
    print(f"\n{len(findings)} finding(s): {severity_counts(findings)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
