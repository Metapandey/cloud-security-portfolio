#!/usr/bin/env python3
"""Check privileged role assignments, activation settings and access reviews.

Usage: pim_check.py ASSIGNMENTS.json SETTINGS.json REVIEWS.json BASELINE.json [--today 2026-11-25]
Exit code 1 when any finding is raised.

Checks:
  PIM-01  Permanent active assignment to a tier 0 role (break-glass accounts are expected)
  PIM-02  Permanent active assignment to another privileged role
  PIM-03  Eligible assignment with no end date
  PIM-04  Tier 0 role activates without approval
  PIM-05  Activation window longer than the limit
  PIM-06  Activation needs no justification, or no MFA
  PIM-07  Privileged role has no access review
  PIM-08  Access review is overdue
  PIM-09  Approval is needed but fewer approvers than the minimum (an admin lockout risk)
  PIM-10  Role held by an account that is not a dedicated admin account
  PIM-11  Access review has fewer than two reviewers
"""
import argparse

from calib import finding, load_json, parse_day, print_findings, severity_counts, sort_findings, today_or


def check(assignments, settings, reviews, base, today):
    cfg, out = base["pim"], []
    bg_prefix, admin_prefix = cfg["breakglass_prefix"], cfg["admin_prefix"]
    tier0, privileged = set(cfg["tier0_roles"]), set(cfg["privileged_roles"])
    for a in assignments:
        who, role = a["principal"], a["role"]
        is_bg = who.startswith(bg_prefix)
        if a["assignmentType"] == "active" and a["permanent"] and not is_bg:
            if role in tier0:
                out.append(finding("PIM-01", "CRITICAL", who, f"permanent active {role}", "make it eligible with approval"))
            elif role in privileged:
                out.append(finding("PIM-02", "HIGH", who, f"permanent active {role}", "make it eligible"))
        if a["assignmentType"] == "eligible" and a["permanent"] and role in privileged:
            out.append(finding("PIM-03", "MEDIUM", who, f"eligible {role} has no end date", "set an expiry and renew through the access review"))
        if a["principalType"] == "user" and not is_bg and not who.startswith(admin_prefix) and role in privileged:
            out.append(finding("PIM-10", "HIGH", who, f"holds {role} on an account that is not a dedicated admin account", "move the role to a separate cloud-only admin account"))
    by_role = {s["role"]: s for s in settings}
    for role in sorted(privileged):
        s = by_role.get(role)
        if not s:
            out.append(finding("PIM-06", "HIGH", role, "no activation settings found", "export the role settings"))
            continue
        limit = cfg["tier0_max_activation_hours"] if role in tier0 else cfg["max_activation_hours"]
        if role in tier0 and not s["requireApproval"]:
            out.append(finding("PIM-04", "HIGH", role, "activates without approval", "require approval"))
        if s["maxActivationHours"] > limit:
            out.append(finding("PIM-05", "MEDIUM", role, f"activation window {s['maxActivationHours']}h, limit {limit}h", "shorten the window"))
        if not s["requireJustification"] or not s["requireMfaOnActivation"]:
            missing = [n for n, v in (("justification", s["requireJustification"]), ("MFA", s["requireMfaOnActivation"])) if not v]
            out.append(finding("PIM-06", "MEDIUM", role, "activation does not require " + " and ".join(missing), "turn both on"))
        if s["requireApproval"] and len(s["approvers"]) < cfg["min_approvers"]:
            out.append(finding("PIM-09", "MEDIUM", role, f"approval needed, {len(s['approvers'])} approver(s), minimum {cfg['min_approvers']}", "name a second approver so one absence cannot block the role"))
    by_review = {r["role"]: r for r in reviews}
    for role in sorted(privileged & {s["role"] for s in settings}):
        r = by_review.get(role)
        if not r:
            if role in tier0 or any(a["role"] == role for a in assignments):
                out.append(finding("PIM-07", "HIGH", role, "no access review", "create a recurring review"))
            continue
        age = (today - parse_day(r["lastCompleted"])).days
        if age > r["frequencyDays"] * cfg["review_overdue_factor"]:
            out.append(finding("PIM-08", "MEDIUM", role, f"last review {age} days ago, frequency {r['frequencyDays']}", "complete the overdue review"))
        if len(r["reviewers"]) < 2:
            out.append(finding("PIM-11", "LOW", role, "one reviewer only", "add a second reviewer"))
    return sort_findings(out)


def main():
    ap = argparse.ArgumentParser()
    for name in ("assignments", "settings", "reviews", "baseline"):
        ap.add_argument(name)
    ap.add_argument("--today")
    args = ap.parse_args()
    findings = check(load_json(args.assignments), load_json(args.settings), load_json(args.reviews),
                     load_json(args.baseline), today_or(args.today))
    if not findings:
        print("No findings.")
        return 0
    print_findings(findings)
    print(f"\n{len(findings)} finding(s): {severity_counts(findings)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
