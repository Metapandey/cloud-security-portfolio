"""Shared helpers for the project 23 scripts. Standard library only."""
import json
import re
from datetime import date, datetime

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
ZERO_ID = re.compile(r"^0{8}-0{4}-0{4}-0{4}-[0-9a-f]{12}$")


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def parse_day(text):
    return datetime.strptime(text[:10], "%Y-%m-%d").date()


def today_or(text):
    return parse_day(text) if text else date.today()


def days_between(later, earlier):
    return (later - earlier).days


def is_example_id(value):
    """True for the all-zero placeholder GUIDs used in the example files."""
    return bool(ZERO_ID.match(str(value)))


def finding(fid, severity, target, detail):
    return {"id": fid, "severity": severity, "target": target, "detail": detail}


def sort_findings(findings):
    return sorted(findings, key=lambda f: (SEVERITY_ORDER[f["severity"]], f["id"], f["target"], f["detail"]))


def severity_counts(findings):
    parts = []
    for sev in SEVERITY_ORDER:
        n = sum(1 for f in findings if f["severity"] == sev)
        if n:
            parts.append(f"{n} {sev.lower()}")
    return ", ".join(parts)


def print_table(headers, rows):
    widths = [max(len(str(x)) for x in [h] + [r[i] for r in rows]) for i, h in enumerate(headers)]

    def line(cells):
        return "  ".join(str(c).ljust(widths[i]) for i, c in enumerate(cells)).rstrip()

    print(line(headers))
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print(line(row))


def report(findings, headers=("SEVERITY", "CHECK", "TARGET", "DETAIL")):
    """Print findings as a table and a summary line. Returns the exit code."""
    findings = sort_findings(findings)
    if not findings:
        print("no findings")
        return 0
    print_table(list(headers), [[f["severity"], f["id"], f["target"], f["detail"]] for f in findings])
    print()
    print(f"{len(findings)} finding(s): {severity_counts(findings)}")
    return 1


def high_privilege(app, standard):
    """Application permissions on the app that the standard calls high privilege."""
    bad = set(standard["high_privilege_application_permissions"])
    return sorted(p["name"] for p in app.get("permissions", []) if p.get("type") == "Application" and p["name"] in bad)


def active_owners(app):
    return [o for o in app.get("owners", []) if o.get("accountEnabled", True)]


def credential_summary(app, today):
    """List credentials with their lifetime in days and days left (negative when expired)."""
    out = []
    for c in app.get("credentials", []):
        start, end = parse_day(c["startDateTime"]), parse_day(c["endDateTime"])
        out.append({
            "type": c["type"],
            "hint": c.get("hint", ""),
            "lifetime": days_between(end, start),
            "left": days_between(end, today),
        })
    return out
