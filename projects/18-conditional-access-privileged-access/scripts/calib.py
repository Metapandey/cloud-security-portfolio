"""Shared helpers for the project 18 checkers. Standard library only.

The policy evaluator here is a small model of Conditional Access, enough to explain
why a sign-in was or was not caught by a policy. It is not the real service. Use the
What If tool and report-only results in your tenant as the final word.
"""
import glob
import json
import os
from datetime import date, datetime

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
REPORT_ONLY = "enabledForReportingButNotEnforced"
ENFORCED = "enabled"
DISABLED = "disabled"

STRENGTH_MFA = "00000000-0000-0000-0000-000000000002"
STRENGTH_PHISHING_RESISTANT = "00000000-0000-0000-0000-000000000004"

CLIENT_TYPES = {
    "browser": "browser",
    "mobile apps and desktop clients": "mobileAppsAndDesktopClients",
    "exchange activesync": "exchangeActiveSync",
}


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load_policies(path):
    """A JSON file holding a list of policies, or a folder of one-policy files."""
    if os.path.isdir(path):
        return [load_json(p) for p in sorted(glob.glob(os.path.join(path, "*.json")))]
    return load_json(path)


def parse_day(text):
    return datetime.strptime(text[:10], "%Y-%m-%d").date()


def today_or(text):
    return parse_day(text) if text else date.today()


def client_type(sign_in_client):
    """Map the sign-in log client name to a Conditional Access client app type."""
    return CLIENT_TYPES.get(str(sign_in_client).strip().lower(), "other")


def short(policy):
    return policy.get("displayName", "unnamed").split(" ")[0]


def finding(fid, severity, target, detail, fix):
    return {"id": fid, "severity": severity, "target": target, "detail": detail, "fix": fix}


def sort_findings(findings):
    return sorted(findings, key=lambda f: (SEVERITY_ORDER[f["severity"]], f["id"], f["target"]))


def severity_counts(findings):
    counts = {name: 0 for name in SEVERITY_ORDER}
    for f in findings:
        counts[f["severity"]] += 1
    return ", ".join(f"{n} {name.lower()}" for name, n in counts.items() if n)


def print_table(rows, headers):
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))
    print("  ".join(h.ljust(widths[i]) for i, h in enumerate(headers)).rstrip())
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print("  ".join(str(c).ljust(widths[i]) for i, c in enumerate(row)).rstrip())


def print_findings(findings):
    print_table([(f["severity"], f["id"], f["target"], f["detail"]) for f in findings],
                ["SEVERITY", "CHECK", "TARGET", "DETAIL"])


def users_block(policy):
    u = policy.get("conditions", {}).get("users", {})
    return {k: set(u.get(k, []) or []) for k in
            ("includeUsers", "excludeUsers", "includeGroups", "excludeGroups", "includeRoles", "excludeRoles")}


def grants(policy):
    g = policy.get("grantControls") or {}
    strength = (g.get("authenticationStrength") or {}).get("id")
    return list(g.get("builtInControls", []) or []), strength, g.get("operator", "OR")


def is_block(policy):
    return "block" in grants(policy)[0]


def location_ids_for(signin, locations):
    """Named location IDs a sign-in belongs to, from its country and trusted flag."""
    ids = {loc["id"] for loc in locations if signin.get("country") in loc.get("countries", [])}
    if signin.get("trusted"):
        ids.add("AllTrusted")
    return ids


def why_not(policy, s, locations):
    """None when the policy conditions match the sign-in, otherwise a reason code."""
    if policy.get("state") == DISABLED:
        return "POLICY_DISABLED"
    cond = policy.get("conditions", {})
    u = users_block(policy)
    groups, roles, uid = set(s.get("groups", [])), set(s.get("roles", [])), s.get("userId", s.get("upn"))
    included = ("All" in u["includeUsers"] or uid in u["includeUsers"] or groups & u["includeGroups"]
                or roles & u["includeRoles"])
    if not included:
        return "USER_NOT_IN_SCOPE"
    if uid in u["excludeUsers"] or groups & u["excludeGroups"] or roles & u["excludeRoles"]:
        return "USER_EXCLUDED"
    apps = cond.get("applications", {})
    inc_apps, exc_apps = set(apps.get("includeApplications", [])), set(apps.get("excludeApplications", []))
    if not ("All" in inc_apps or s.get("appId") in inc_apps) or s.get("appId") in exc_apps:
        return "APP_NOT_IN_SCOPE"
    types = cond.get("clientAppTypes", ["all"])
    if "all" not in types and client_type(s.get("client")) not in types:
        return "CLIENT_APP_NOT_IN_SCOPE"
    loc = cond.get("locations")
    if loc:
        mine = location_ids_for(s, locations)
        inc, exc = set(loc.get("includeLocations", [])), set(loc.get("excludeLocations", []))
        if inc and not ("All" in inc or mine & inc):
            return "LOCATION_NOT_IN_SCOPE"
        if exc and mine & exc:
            return "LOCATION_EXCLUDED"
    return None


def _satisfied(control, s):
    auth = s.get("auth", "password")
    if control == "mfa":
        return auth in ("mfa", "fido2")
    if control == "compliantDevice":
        return s.get("device") == "compliant"
    if control == "compliantApplication":
        return bool(s.get("appProtection"))
    return False


def decide(policies, s, locations, include_report_only=False):
    """Return (outcome, detail). outcome is ALLOW, LIMITED or BLOCK."""
    limited = False
    for p in policies:
        live = p.get("state") == ENFORCED or (include_report_only and p.get("state") == REPORT_ONLY)
        if not live or why_not(p, s, locations) is not None:
            continue
        controls, strength, operator = grants(p)
        if "block" in controls:
            return "BLOCK", f"{short(p)} block"
        checks = [(c, _satisfied(c, s)) for c in controls]
        if strength == STRENGTH_PHISHING_RESISTANT:
            checks.append(("phishing-resistant MFA", s.get("auth") == "fido2"))
        elif strength:
            checks.append(("MFA strength", s.get("auth") in ("mfa", "fido2")))
        if checks:
            ok = all(v for _, v in checks) if operator == "AND" else any(v for _, v in checks)
            if not ok:
                missing = ", ".join(c for c, v in checks if not v)
                return "BLOCK", f"{short(p)} needs {missing}"
        if (p.get("sessionControls") or {}).get("applicationEnforcedRestrictions", {}).get("isEnabled"):
            limited = True
    return ("LIMITED", "limited browser session") if limited else ("ALLOW", "no extra control")
