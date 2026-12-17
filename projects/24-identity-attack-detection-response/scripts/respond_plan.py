#!/usr/bin/env python3
"""Turn alerts into a response plan and enforce the analyst approval gate.

Nothing is executed. The script reads alerts (from detect_local.py --json) and an optional list of
approval records, then prints each planned action with its state:

    AUTO      tier 0, read only, safe to run without a person
    WAITING   tier 1, disruptive, no valid approval yet
    APPROVED  tier 1 with a valid approval. The command is printed for the analyst to run
    EXPIRED   an approval exists but is older than the limit in the standard
    REJECTED  the approval breaks a rule (self approval, no ticket)
    REFUSED   the target is a break-glass account. Manual only, by the incident lead

Rules come from the "approval" block of the standard: age limit, ticket required, approver must
differ from the requester, privileged accounts need a second approver, break-glass is refused.

Usage:
    respond_plan.py STANDARD ALERTS_JSON [--approvals FILE] --now 2026-12-16T10:00:00Z [--watchlists DIR]
"""
import argparse
import sys

import idlib as lib


def expand(std, alert):
    """One row per action and target for an alert."""
    det = lib.detection(std, alert["detection"])
    names = list(det["response"]["auto"]) + list(det["response"]["approval"])
    if alert["escalate"]:
        names += det["response"]["approval_if_escalate"]
    t = alert["targets"]
    rows = []
    for name in names:
        action = std["actions"][name]
        kind = action["target"]
        if kind == "incident":
            targets = [alert["id"]]
        elif kind == "user":
            targets = t["users"]
        elif kind == "ip":
            targets = t["ips"]
        else:
            targets = [a["app_id"] for a in t["apps"]]
        for target in targets:
            rows.append((name, target))
    return rows


def render(std, alert, name, target):
    text = std["actions"][name]["command"]
    app_ids = {a["app_id"] for a in alert["targets"]["apps"]}
    return text.replace("{user}", target).replace("{ip}", target).replace("{app_id}", target if target in app_ids else "")


def judge(std, alert, name, target, approvals, wl, now):
    rule = std["approval"]
    action = std["actions"][name]
    if action["tier"] == 0:
        return "AUTO", "read only"
    who = target.lower()
    if who in wl["break_glass"]:
        return "REFUSED", "break-glass account, manual only by the incident lead"
    mine = [a for a in approvals if a["alert"] == alert["id"] and a["action"] == name and a["target"].lower() == who]
    if not mine:
        return "WAITING", "needs analyst approval"
    record = mine[-1]
    age = (now - lib.parse_time(record["approved_at"])).total_seconds() / 60
    if rule["require_ticket"] and not record.get("ticket"):
        return "REJECTED", "no ticket on the approval"
    if rule["approver_must_differ_from_requester"] and record["approved_by"] == record["requested_by"]:
        return "REJECTED", "approver is the requester"
    if age > rule["max_age_minutes"]:
        return "EXPIRED", f'approved {int(age)} minutes ago, limit is {rule["max_age_minutes"]}'
    if rule["privileged_needs_second_approver"] and who in wl["privileged"]:
        second = record.get("second_approved_by")
        if not second or second in (record["approved_by"], record["requested_by"]):
            return "WAITING", "privileged account, needs a second approver"
    return "APPROVED", f'by {record["approved_by"]}, ticket {record["ticket"]}'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("alerts")
    ap.add_argument("--approvals")
    ap.add_argument("--now", required=True)
    ap.add_argument("--watchlists", default="watchlists")
    args = ap.parse_args()
    std = lib.load_json(args.standard)
    alerts = lib.load_json(args.alerts)
    approvals = lib.load_json(args.approvals) if args.approvals else []
    wl = lib.watchlists(args.watchlists)
    now = lib.parse_time(args.now)
    rows, approved = [], []
    for alert in alerts:
        for name, target in expand(std, alert):
            state, reason = judge(std, alert, name, target, approvals, wl, now)
            rows.append((alert["id"], name, target, state, reason))
            if state == "APPROVED":
                approved.append((alert, name, target))
    print(f"{len(alerts)} alert(s), {len(approvals)} approval record(s), clock {lib.fmt_time(now)}")
    lib.print_table(["ALERT", "ACTION", "TARGET", "STATE", "REASON"], rows)
    counts = {}
    for r in rows:
        counts[r[3]] = counts.get(r[3], 0) + 1
    print("summary: " + ", ".join(f"{n} {s.lower()}" for s, n in sorted(counts.items())))
    if approved:
        print("\nApproved commands (printed, not run):")
        for alert, name, target in approved:
            print(f"  [{alert['id']}] {render(std, alert, name, target)}")
    print("\nNothing was executed. Tier 1 actions are never run without an APPROVED row.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
