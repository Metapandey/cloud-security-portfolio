#!/usr/bin/env python3
"""Check an Entra Conditional Access policy export against the Zero Trust identity baseline.

Usage:
  ca_coverage.py POLICIES.json BASELINE.json [--today YYYY-MM-DD]

POLICIES.json is the list of policies from Microsoft Graph (identity/conditionalAccess/policies),
written by scripts/collect-entra-exports.sh. BASELINE.json is config/baseline.json.

Control coverage (one row each in the matrix)
  ZT-02  Legacy authentication blocked for everyone
  ZT-03  Every admin role needs phishing-resistant MFA
  ZT-04  Employees need MFA on all apps
  ZT-05  Guests need MFA on all apps
  ZT-06  Unmanaged devices cannot reach company data with full access
  ZT-07  Sign-in risk and user risk have a response
  ZT-10  Security info registration is protected

Hygiene findings
  ZT-01  Policy can reach the break-glass accounts and does not exclude their group
  ZT-08  Policy has sat in report-only longer than the baseline allows
  ZT-09  Policy excludes named users instead of a group with an owner
  ZT-11  Disabled policy still in the tenant

Status per control: PASS, PARTIAL (a policy exists but it is not enforced or not wide enough)
or GAP (nothing covers it). Exit code 0 when every control passes and there are no findings,
1 otherwise, 2 on bad usage. Pass --today to fix the clock so the output repeats.
"""
import argparse
import sys

from ztlib import (ENFORCED, REPORT_ONLY, finding, grant_controls, is_block, load_json, parse_day,
                   policy_users, print_findings, print_table, severity_counts, sort_findings, today_or)

GLOBAL_ADMIN = "62e90394-69f5-4237-9190-012177145e10"


def active(policies):
    return [p for p in policies if p["state"] in (ENFORCED, REPORT_ONLY)]


def covers_all_apps(p):
    apps = p["conditions"]["applications"]
    return "All" in apps.get("includeApplications", []) and not apps.get("excludeApplications")


def has_mfa(p):
    controls, strength, _ = grant_controls(p)
    return "mfa" in controls or strength is not None


def state_text(p):
    return "enforced" if p["state"] == ENFORCED else "report-only"


def reaches_breakglass(p, bg_group):
    inc_users, _, inc_groups, _, inc_roles, _, _ = policy_users(p)
    return "All" in inc_users or bg_group in inc_groups or GLOBAL_ADMIN in inc_roles


def pick_state(candidates):
    """candidates: list of (policy, wide_enough). Returns PASS, PARTIAL or GAP and the evidence text."""
    if not candidates:
        return "GAP", "no policy"
    for p, ok in candidates:
        if p["state"] == ENFORCED and ok:
            return "PASS", p["displayName"]
    p = candidates[0][0]
    return "PARTIAL", f"{p['displayName']} ({state_text(p)})"


def run(policies, base, today):
    out = []
    rows = []
    bg = base["breakGlass"]["groupId"]
    emp = base["personas"]["employees"]["groupId"]
    strength_pr = base["authStrength"]["phishingResistant"]
    pol = base["policy"]
    live = active(policies)

    # ZT-01 break-glass exclusion
    for p in live:
        if reaches_breakglass(p, bg) and bg not in policy_users(p)[3]:
            sev = "CRITICAL" if p["state"] == ENFORCED else "HIGH"
            out.append(finding("ZT-01", sev, p["displayName"], f"{state_text(p)} policy can reach break-glass accounts and does not exclude {base['breakGlass']['name']}",
                               "Add the break-glass group to the excluded groups, then monitor those accounts with queries/breakglass-signins.kql."))

    # ZT-02 legacy authentication
    cands = []
    for p in live:
        types = set(p["conditions"].get("clientAppTypes", []))
        inc_users = policy_users(p)[0]
        wide = {"exchangeActiveSync", "other"} <= types and "All" in inc_users and is_block(p) and covers_all_apps(p)
        if is_block(p) and ({"exchangeActiveSync", "other"} & types):
            cands.append((p, wide))
    status, ev = pick_state(cands)
    rows.append(("ZT-02", "Legacy authentication blocked", status, ev))
    if status == "GAP":
        out.append(finding("ZT-02", "HIGH", "tenant", "no policy blocks legacy authentication", "Create CA001 in report-only, review the sign-ins that use legacy clients, then enforce."))
    elif status == "PARTIAL":
        out.append(finding("ZT-02", "MEDIUM", ev, "legacy authentication block is not enforced or not wide enough", "Move to enforced once the report-only review is clean."))

    # ZT-03 admins
    admin_roles = set(base["adminRoles"])
    cands = []
    covered = set()
    for p in live:
        inc_roles = policy_users(p)[4]
        if inc_roles & admin_roles:
            _, strength, _ = grant_controls(p)
            ok = strength == strength_pr
            cands.append((p, ok and covered_all(p, admin_roles)))
            if ok and p["state"] == ENFORCED:
                covered |= inc_roles
            if not ok:
                out.append(finding("ZT-03", "MEDIUM", p["displayName"], "admin policy does not require the phishing-resistant authentication strength", "Select the built-in Phishing-resistant MFA strength."))
            missing = sorted(base["adminRoles"][r] for r in admin_roles - inc_roles)
            if missing:
                out.append(finding("ZT-03", "HIGH", p["displayName"], "admin roles not covered: " + ", ".join(missing), "Add the missing roles, or move to role-assignable groups for admin accounts."))
    status, ev = pick_state(cands)
    if status == "PASS" and (admin_roles - covered):
        status = "PARTIAL"
    rows.append(("ZT-03", "Admins need phishing-resistant MFA", status, ev))
    if status == "GAP":
        out.append(finding("ZT-03", "CRITICAL", "tenant", "no policy protects administrator roles", "Create CA002 for the admin roles with the phishing-resistant strength."))
    elif status == "PARTIAL" and cands and cands[0][0]["state"] != ENFORCED:
        out.append(finding("ZT-03", "HIGH", cands[0][0]["displayName"], "admin policy is report-only, so admins are not protected yet", "Review report-only results and enforce with break-glass excluded."))

    # ZT-04 employees MFA
    cands = []
    for p in live:
        inc_users, _, inc_groups = policy_users(p)[:3]
        if ("All" in inc_users or emp in inc_groups) and has_mfa(p) and not is_block(p) and not p["conditions"].get("signInRiskLevels"):
            cands.append((p, covers_all_apps(p)))
    status, ev = pick_state(cands)
    rows.append(("ZT-04", "Employees need MFA on all apps", status, ev))
    if status == "GAP":
        out.append(finding("ZT-04", "CRITICAL", "tenant", "no policy requires MFA for employees", "Create CA003 for the employee group on all apps."))
    elif status == "PARTIAL":
        out.append(finding("ZT-04", "MEDIUM", ev, "employee MFA is not enforced or does not cover all apps", "Enforce it and cover all cloud apps."))

    # ZT-05 guests MFA
    cands = []
    for p in live:
        if policy_users(p)[6] and has_mfa(p) and not is_block(p):
            cands.append((p, covers_all_apps(p)))
    status, ev = pick_state(cands)
    rows.append(("ZT-05", "Guests need MFA on all apps", status, ev))
    if status == "GAP":
        out.append(finding("ZT-05", "HIGH", "tenant", "no policy requires MFA for guests", "Create CA004 for guest and external users on all apps."))
    elif status == "PARTIAL":
        apps = ev
        out.append(finding("ZT-05", "MEDIUM", apps, "guest MFA covers only some apps or is not enforced", "Target all cloud apps. Trust MFA from the partner tenant only through cross-tenant access settings."))

    # ZT-06 unmanaged devices
    cands = []
    for p in live:
        controls = grant_controls(p)[0]
        sess = p.get("sessionControls") or {}
        device_grant = bool({"compliantDevice", "domainJoinedDevice"} & controls)
        limited = bool(sess.get("applicationEnforcedRestrictions", {}).get("isEnabled"))
        if device_grant or limited:
            cands.append((p, device_grant or limited))
    status, ev = pick_state(cands)
    rows.append(("ZT-06", "Unmanaged devices limited", status, ev))
    if status == "GAP":
        out.append(finding("ZT-06", "HIGH", "tenant", "no policy limits access from unmanaged devices", "Create CA005: compliant device for managed staff, limited web session for everyone else."))
    elif status == "PARTIAL":
        out.append(finding("ZT-06", "MEDIUM", ev, "device policy is not enforced", "Enforce after checking device compliance coverage in Intune."))

    # ZT-07 risk
    sign_in = [(p, True) for p in live if p["conditions"].get("signInRiskLevels") and has_mfa(p)]
    user_risk = [(p, True) for p in live if p["conditions"].get("userRiskLevels")]
    s1, e1 = pick_state(sign_in)
    s2, e2 = pick_state(user_risk)
    if not pol["requireRiskPolicies"]:
        status, ev = "PASS", "not required by baseline"
    elif s1 == "PASS" and s2 == "PASS":
        status, ev = "PASS", f"{e1}; {e2}"
    elif s1 == "GAP" and s2 == "GAP":
        status, ev = "GAP", "no sign-in risk and no user risk policy"
    else:
        status = "PARTIAL"
        ev = f"sign-in risk: {e1}; user risk: {e2}"
    rows.append(("ZT-07", "Sign-in and user risk handled", status, ev))
    if status in ("GAP", "PARTIAL") and pol["requireRiskPolicies"]:
        if s2 == "GAP":
            out.append(finding("ZT-07", "MEDIUM", "tenant", "no user risk policy", "Create a policy for high user risk that requires a secure password change."))
        if s1 != "PASS":
            out.append(finding("ZT-07", "MEDIUM", "tenant" if s1 == "GAP" else e1, "sign-in risk policy is missing or not enforced", "Enforce after the report-only review."))

    # ZT-10 security info registration
    cands = []
    for p in live:
        if "urn:user:registersecurityinfo" in p["conditions"]["applications"].get("includeUserActions", []):
            cands.append((p, True))
    status, ev = pick_state(cands)
    rows.append(("ZT-10", "Security info registration protected", status, ev))
    if status == "GAP":
        out.append(finding("ZT-10", "MEDIUM", "tenant", "security info registration is open from anywhere", "Restrict registration to trusted locations or require a Temporary Access Pass."))
    elif status == "PARTIAL":
        out.append(finding("ZT-10", "MEDIUM", ev, "registration policy is not enforced", "Enforce it."))

    # Hygiene
    for p in policies:
        if p["state"] == REPORT_ONLY:
            age = (today - parse_day(p["modifiedDateTime"])).days
            if age > pol["maxReportOnlyDays"]:
                out.append(finding("ZT-08", "MEDIUM", p["displayName"], f"report-only for {age} days, limit {pol['maxReportOnlyDays']}", "Review the results and enforce, or switch it off and record why."))
        if p["state"] != "disabled":
            named = policy_users(p)[1]
            if len(named) > pol["maxNamedUserExclusions"]:
                out.append(finding("ZT-09", "MEDIUM", p["displayName"], f"{len(named)} named user exclusion(s)", "Replace with an exclusion group that has an owner, an expiry and a review date."))
        if p["state"] == "disabled":
            out.append(finding("ZT-11", "LOW", p["displayName"], "policy is disabled", "Enforce it, move it to report-only or delete it."))
    return rows, sort_findings(out)


def covered_all(p, admin_roles):
    return admin_roles <= policy_users(p)[4]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("policies")
    ap.add_argument("baseline")
    ap.add_argument("--today")
    args = ap.parse_args()
    policies = load_json(args.policies)
    base = load_json(args.baseline)
    rows, findings = run(policies, base, today_or(args.today))

    print_table(rows, ["CONTROL", "WHAT IT PROVES", "STATUS", "EVIDENCE"])
    print()
    if findings:
        print_findings(findings)
        print(f"\n{len(findings)} findings: {severity_counts(findings)}")
    else:
        print("No findings.")
    bad = [r for r in rows if r[2] != "PASS"]
    return 1 if (findings or bad) else 0


if __name__ == "__main__":
    sys.exit(main())
