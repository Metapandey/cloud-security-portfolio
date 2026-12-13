#!/usr/bin/env python3
"""Sort risky users into a disposition and a response time. It recommends and calls nothing.

Usage: triage.py STANDARD.json RISK_EVENTS.json CONTEXT.json [--today YYYY-MM-DD]
RISK_EVENTS.json is the risky users report with each user's risk detections. CONTEXT.json holds
what the support desk would otherwise look up by hand: travel records, approved egress ranges and
device enrolment dates.

Dispositions, in the order the rules run:
  INVESTIGATE          break-glass account with any risk event (analyst, urgent)
  REMEDIATED           risk already closed, for example by MFA or a secure password change
  CONFIRM_COMPROMISED  a compromise-type detection. An analyst approves the confirm, session revoke and reset
  INVESTIGATE          an admin, a high risk level, or an event nothing in the context explains
  SUPPORT_CALLBACK     every event is explained and risk is medium. The desk calls back, verifies, then dismisses
  WAIT                 every event is explained and risk is low. Review again after the wait window
A disruptive step (confirm compromised, revoke sessions, disable) is never taken here. Exit code 1
when any user is CONFIRM_COMPROMISED, so a scheduler can raise an alert. Standard library only.
"""
import argparse
import sys
from datetime import timedelta

from risklib import load_json, parse_day, print_table, today_or

ACTIONS = {
    "CONFIRM_COMPROMISED": "analyst approves: confirm compromised, revoke sessions, reset credentials, open incident",
    "INVESTIGATE": "analyst reviews sign-ins and sessions before any dismiss",
    "SUPPORT_CALLBACK": "desk calls the number on file, runs the script, then dismisses or escalates",
    "WAIT": "no action. Review again if the risk level rises",
    "REMEDIATED": "none. Note the detail in the weekly review",
}


def explain(event, upn, ctx, std, today):
    """Return a short reason when the context explains the event, or None."""
    tri = std["triage"]
    if event["type"] not in tri["explainable_event_types"]:
        return None
    day = parse_day(event["time"])
    for t in ctx.get("travel", []):
        if t["upn"] == upn and t["country"] == event["country"]:
            grace = timedelta(days=tri["travel_grace_days"])
            if parse_day(t["from"]) - grace <= day <= parse_day(t["to"]) + grace:
                return f"travel record covers {event['country']}"
    for e in ctx.get("approved_egress", []):
        if event["ip"].startswith(e["prefix"]):
            return f"IP is the {e['name']} egress"
    if event["type"] == "unfamiliarFeatures" and event["mfa_completed"]:
        for d in ctx.get("device_enrolments", []):
            if d["upn"] == upn and 0 <= (day - parse_day(d["enrolled_on"])).days <= tri["new_device_grace_days"]:
                return "new device enrolled in the last week and MFA completed"
    return None


def triage(user, ctx, std, today):
    tri, upn = std["triage"], user["upn"]
    events = user["events"]
    if user["userType"] == "breakglass":
        return "INVESTIGATE", "break-glass account has a risk event"
    if user["riskState"] in ("remediated", "dismissed", "confirmedSafe"):
        return "REMEDIATED", user["riskDetail"]
    bad = sorted({e["type"] for e in events if e["type"] in tri["compromise_event_types"]})
    if bad:
        return "CONFIRM_COMPROMISED", ", ".join(bad)
    if user["userType"] == "admin":
        return "INVESTIGATE", "admin account"
    if user["riskLevel"] == "high":
        return "INVESTIGATE", "high risk is never dismissed on context alone"
    reasons = [explain(e, upn, ctx, std, today) for e in events]
    if all(reasons):
        return ("SUPPORT_CALLBACK" if user["riskLevel"] == "medium" else "WAIT"), "; ".join(sorted(set(reasons)))
    open_events = sorted({e["type"] + " from " + e["country"] for e, r in zip(events, reasons) if not r})
    return "INVESTIGATE", "not explained: " + ", ".join(open_events)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("standard")
    ap.add_argument("risk_events")
    ap.add_argument("context")
    ap.add_argument("--today")
    args = ap.parse_args()
    std, users, ctx = load_json(args.standard), load_json(args.risk_events), load_json(args.context)
    today = today_or(args.today)
    sla = std["triage"]["sla_hours"]
    order = ["CONFIRM_COMPROMISED", "INVESTIGATE", "SUPPORT_CALLBACK", "WAIT", "REMEDIATED"]
    results = []
    for u in users:
        disp, why = triage(u, ctx, std, today)
        hours = "-" if disp == "REMEDIATED" else f"{sla[disp.lower()]}h"
        results.append((order.index(disp), u["upn"].split("@")[0], u["riskLevel"], disp, hours, why))
    results.sort(key=lambda r: (r[0], r[1]))
    print_table(["USER", "RISK", "DISPOSITION", "SLA", "WHY"], [r[1:] for r in results])
    print()
    counts = {d: sum(1 for r in results if r[3] == d) for d in order}
    print(", ".join(f"{n} {d.lower().replace('_', ' ')}" for d, n in counts.items() if n))
    for d in order[:4]:
        if counts[d]:
            print(f"{d}: {ACTIONS[d]}")
    return 1 if counts["CONFIRM_COMPROMISED"] else 0


if __name__ == "__main__":
    sys.exit(main())
