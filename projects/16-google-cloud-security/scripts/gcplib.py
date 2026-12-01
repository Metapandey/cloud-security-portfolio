"""Small shared helpers for the project 16 checkers. Standard library only."""
import json
from datetime import date, datetime

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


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
