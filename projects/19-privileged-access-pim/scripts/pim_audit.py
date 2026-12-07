#!/usr/bin/env python3
"""Compare privileged access with the standard in catalog.json.

Usage: pim_audit.py CATALOG ACCOUNTS SETTINGS REVIEWS --assignments A.json [B.json ...] [--today 2026-11-25]
Exit code 1 when any finding is raised.

Checks:
  PA-01  Permanent active assignment to a tier 0 role (break-glass accounts are expected)
  PA-02  Permanent active assignment to a tier 1 or tier 2 role
  PA-03  Eligible assignment with no end date, or longer than the tier allows
  PA-04  Role settings missing from the export
  PA-05  Role setting differs from the standard (window, approval, approvers, MFA, justification, ticket)
  PA-06  Access review missing, overdue, or with too few reviewers
  PA-07  Role held on an account that is not a dedicated cloud-only admin account
  PA-08  Role holder has no phishing-resistant sign-in method
  PA-09  Break-glass accounts: wrong count, or not signed in within the test window
  PA-10  More Global Administrator holders than the limit
  PA-11  Workload identity holds a privileged role permanently
"""
import argparse

from pimlib import (catalog_roles, finding, load_json, load_many, parse_day, print_findings, role_key,
                    role_label, severity_counts, sort_findings, today_or)


def check(catalog, accounts, settings, reviews, assignments, today):
    out = []
    roles = {role_key({"plane": r["plane"], "role": r["name"], "scope": r["scope"]}): r for r in catalog_roles(catalog)}
    bg_prefix = catalog["break_glass"]["prefix"]
    admin_prefix = catalog["admin_accounts"]["prefix"]
    pr_methods = set(catalog["phishing_resistant_methods"])
    acct = {a["upn"]: a for a in accounts}

    # Assignments
    for a in assignments:
        role = roles.get(role_key(a))
        if not role:
            continue
        who, label = a["principal"], role_label(a)
        is_bg = who.startswith(bg_prefix)
        if a["assignmentType"] == "active" and a["permanent"] and not is_bg:
            if a["principalType"] == "servicePrincipal":
                out.append(finding("PA-11", "MEDIUM", who, f"workload identity holds {label} permanently",
                                   "replace with the narrowest app permission or role, see project 23"))
            elif role["tier"] == "tier0":
                out.append(finding("PA-01", "CRITICAL", who, f"permanent active {label}", "make it eligible with approval"))
            else:
                out.append(finding("PA-02", "HIGH", who, f"permanent active {label}", "make it eligible"))
        if a["assignmentType"] == "eligible":
            if a["permanent"]:
                out.append(finding("PA-03", "MEDIUM", who, f"eligible {label} has no end date",
                                   f"set an expiry of {role['max_eligibility_days']} days or less and renew through the review"))
            elif role["max_eligibility_days"]:
                days = (parse_day(a["endDateTime"]) - today).days
                if days > role["max_eligibility_days"]:
                    out.append(finding("PA-03", "LOW", who, f"eligible {label} runs {days} more days, limit {role['max_eligibility_days']}",
                                       "shorten the expiry"))
        if a["principalType"] == "user" and not is_bg:
            info = acct.get(who)
            if not who.startswith(admin_prefix) or (info and info["kind"] != "admin"):
                out.append(finding("PA-07", "HIGH", who, f"holds {label} on an account that is not a dedicated admin account",
                                   "move the role to a separate admin account"))
            elif info and (not info["cloudOnly"] or info["hasMailbox"]):
                why = "synced from on-premises" if not info["cloudOnly"] else "has a mailbox"
                out.append(finding("PA-07", "HIGH", who, f"admin account for {label} is not a clean cloud-only account ({why})",
                                   "use a cloud-only account with no mailbox"))
            if info and info["methods"] and not (set(info["methods"]) & pr_methods) and a["assignmentType"] in ("eligible", "active"):
                out.append(finding("PA-08", "MEDIUM", who, f"no phishing-resistant method registered ({', '.join(info['methods'])})",
                                   "register a security key, Windows Hello or a certificate"))

    # One PA-07 and one PA-08 line per person is enough
    dedup, keyset = [], set()
    for f in out:
        if f["id"] in ("PA-07", "PA-08"):
            k = (f["id"], f["target"])
            if k in keyset:
                continue
            keyset.add(k)
        dedup.append(f)
    out = dedup

    # Role settings against the standard
    by_set = {role_key(s): s for s in settings}
    for key, role in sorted(roles.items()):
        label = role_label({"plane": role["plane"], "role": role["name"], "scope": role["scope"]})
        s = by_set.get(key)
        if not s:
            out.append(finding("PA-04", "HIGH", label, "no role settings found in the export", "export the role settings"))
            continue
        if s["maxActivationHours"] > role["max_activation_hours"]:
            out.append(finding("PA-05", "MEDIUM", label, f"activation window {s['maxActivationHours']}h, standard {role['max_activation_hours']}h", "shorten the window"))
        if role["require_approval"] and not s["requireApproval"]:
            out.append(finding("PA-05", "HIGH", label, "activates without approval, standard requires it", "require approval"))
        if role["require_approval"] and s["requireApproval"] and len(s["approvers"]) < role["min_approvers"]:
            out.append(finding("PA-05", "MEDIUM", label, f"approval needed, {len(s['approvers'])} approver(s), minimum {role['min_approvers']}",
                               "name a second approver so one absence cannot block the role"))
        missing = [n for n, std, cur in (("justification", role["require_justification"], s["requireJustification"]),
                                         ("MFA", role["require_mfa"] and not role["use_auth_context"], s["requireMfaOnActivation"]),
                                         ("ticket", role["require_ticket"], s["requireTicket"])) if std and not cur]
        if missing:
            out.append(finding("PA-05", "MEDIUM", label, "activation does not require " + " and ".join(missing), "turn it on"))
        if role["use_auth_context"] and not s.get("useAuthContext"):
            out.append(finding("PA-05", "MEDIUM", label, "no authentication context on activation", "attach the tier 0 authentication context"))
        if s["allowPermanentActive"] and not role["allow_permanent_active"]:
            out.append(finding("PA-05", "MEDIUM", label, "settings allow a permanent active assignment", "turn off permanent active assignments"))
        if s["maxEligibilityDays"] == 0 or s["maxEligibilityDays"] > role["max_eligibility_days"]:
            now = "no limit" if s["maxEligibilityDays"] == 0 else f"{s['maxEligibilityDays']} days"
            out.append(finding("PA-05", "LOW", label, f"eligibility length {now}, standard {role['max_eligibility_days']} days", "set the expiry rule"))

    # Reviews
    by_rev = {role_key(r): r for r in reviews}
    for key, role in sorted(roles.items()):
        label = role_label({"plane": role["plane"], "role": role["name"], "scope": role["scope"]})
        held = any(role_key(a) == key for a in assignments)
        r = by_rev.get(key)
        if not r:
            if held:
                out.append(finding("PA-06", "HIGH" if role["tier"] == "tier0" else "MEDIUM", label, "no access review", "create a recurring review"))
            continue
        age = (today - parse_day(r["lastCompleted"])).days
        if age > role["review_frequency_days"] * catalog["review_overdue_factor"]:
            out.append(finding("PA-06", "MEDIUM", label, f"last review {age} days ago, frequency {role['review_frequency_days']}", "complete the overdue review"))
        if len(r["reviewers"]) < role["min_reviewers"]:
            out.append(finding("PA-06", "LOW", label, f"{len(r['reviewers'])} reviewer(s), standard {role['min_reviewers']}", "add a reviewer"))

    # Break-glass accounts and Global Administrator count
    bg = [a for a in accounts if a["kind"] == "breakglass"]
    expected = catalog["break_glass"]["expected_count"]
    if len(bg) != expected:
        out.append(finding("PA-09", "HIGH", "break-glass accounts", f"{len(bg)} found, expected {expected}", "keep exactly the expected number"))
    for a in bg:
        last = a["lastSignIn"]
        if not last:
            out.append(finding("PA-09", "HIGH", a["upn"], "never signed in, the account is untested", "run a sign-in test and record it"))
        elif (today - parse_day(last)).days > catalog["break_glass"]["test_every_days"]:
            out.append(finding("PA-09", "MEDIUM", a["upn"], f"last sign-in {last}, test every {catalog['break_glass']['test_every_days']} days", "run the sign-in test"))
    holders = {a["principal"] for a in assignments if a["role"] == "Global Administrator" and a["plane"] == "entra"}
    limit = catalog["admin_accounts"]["max_global_admin_holders"]
    if len(holders) > limit:
        out.append(finding("PA-10", "MEDIUM", "Global Administrator", f"{len(holders)} holders (eligible or active), limit {limit}", "remove holders who can work with a narrower role"))
    return sort_findings(out)


def main():
    ap = argparse.ArgumentParser()
    for name in ("catalog", "accounts", "settings", "reviews"):
        ap.add_argument(name)
    ap.add_argument("--assignments", nargs="+", required=True)
    ap.add_argument("--today")
    args = ap.parse_args()
    findings = check(load_json(args.catalog), load_json(args.accounts), load_json(args.settings),
                     load_json(args.reviews), load_many(args.assignments), today_or(args.today))
    if not findings:
        print("No findings.")
        return 0
    print_findings(findings)
    print(f"\n{len(findings)} finding(s): {severity_counts(findings)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
