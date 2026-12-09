"""Shared helpers for the project 20 scripts. Standard library only."""
import csv
import json
from datetime import date, datetime, timedelta

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load_csv(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def parse_day(text):
    return datetime.strptime(text[:10], "%Y-%m-%d").date()


def today_or(text):
    return parse_day(text) if text else date.today()


def days_between(later, earlier):
    return (later - earlier).days


def add_days(day, n):
    return day + timedelta(days=n)


def persona_of(user):
    """employee, contractor or guest, from the directory attributes."""
    if user["userType"] == "Guest":
        return "guest"
    if (user.get("employeeType") or "").lower() == "contractor":
        return "contractor"
    return "employee"


def package_index(standard):
    return {p["id"]: p for p in standard["packages"]}


def user_index(users):
    return {u["upn"].lower(): u for u in users}


def direct_reports(users, upn):
    return [u for u in users if (u.get("manager") or "").lower() == upn.lower() and u["accountEnabled"]]


def delivered(assignments, upn=None):
    """Assignments that grant access today. Expired and denied rows do not count."""
    return [a for a in assignments if a["state"] == "Delivered" and (upn is None or a["user"].lower() == upn.lower())]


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
    """Plain text table with two space gaps, like the other projects."""
    widths = [max(len(str(x)) for x in [h] + [r[i] for r in rows]) for i, h in enumerate(headers)]
    line = lambda cells: "  ".join(str(c).ljust(widths[i]) for i, c in enumerate(cells)).rstrip()
    print(line(headers))
    print("  ".join("-" * w for w in widths))
    for row in rows:
        print(line(row))
