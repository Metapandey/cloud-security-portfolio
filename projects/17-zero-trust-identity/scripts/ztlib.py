"""Small shared helpers for the project 17 checkers. Standard library only."""
import json
from datetime import date, datetime

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}

REPORT_ONLY = "enabledForReportingButNotEnforced"
ENFORCED = "enabled"


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def parse_day(text):
    """Return a date from 2026-11-25 or 2026-11-25T09:15:00Z."""
    return datetime.strptime(text[:10], "%Y-%m-%d").date()


def today_or(text):
    return parse_day(text) if text else date.today()


def finding(fid, severity, target, detail, fix):
    return {"id": fid, "severity": severity, "target": target, "detail": detail, "fix": fix}


def sort_findings(findings):
    return sorted(findings, key=lambda f: (SEVERITY_ORDER[f["severity"]], f["id"], f["target"]))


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
    rows = [(f["severity"], f["id"], f["target"], f["detail"]) for f in findings]
    print_table(rows, ["SEVERITY", "CHECK", "TARGET", "DETAIL"])


def severity_counts(findings):
    counts = {name: 0 for name in SEVERITY_ORDER}
    for f in findings:
        counts[f["severity"]] += 1
    return ", ".join(f"{n} {name.lower()}" for name, n in counts.items() if n)


def policy_users(policy):
    """Return (includeUsers, excludeUsers, includeGroups, excludeGroups, includeRoles, excludeRoles, guests)."""
    u = policy.get("conditions", {}).get("users", {})
    return (
        set(u.get("includeUsers", [])), set(u.get("excludeUsers", [])),
        set(u.get("includeGroups", [])), set(u.get("excludeGroups", [])),
        set(u.get("includeRoles", [])), set(u.get("excludeRoles", [])),
        u.get("includeGuestsOrExternalUsers"),
    )


def grant_controls(policy):
    g = policy.get("grantControls") or {}
    return set(g.get("builtInControls", [])), (g.get("authenticationStrength") or {}).get("id"), g.get("operator", "OR")


def is_block(policy):
    return "block" in grant_controls(policy)[0]
