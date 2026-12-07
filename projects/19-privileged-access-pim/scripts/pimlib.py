"""Shared helpers for the project 19 scripts. Standard library only."""
import json
import re
from datetime import date, datetime

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def load_many(paths):
    """Load several JSON list files and join them into one list."""
    rows = []
    for path in paths:
        rows.extend(load_json(path))
    return rows


def parse_day(text):
    return datetime.strptime(text[:10], "%Y-%m-%d").date()


def parse_time(text):
    return datetime.strptime(text[:19], "%Y-%m-%dT%H:%M:%S")


def today_or(text):
    return parse_day(text) if text else date.today()


def role_key(row):
    """One key per role at one scope, shared by assignments, settings and reviews."""
    return (row["plane"], row["role"], row.get("scope", "/"))


def role_label(row):
    scope = row.get("scope", "/")
    if row["plane"] == "azure":
        tail = scope.rsplit("/", 1)[-1]
        if scope.startswith("/subscriptions/"):
            tail = "subscription ..." + tail[-4:]
        return f"{row['role']} (Azure, {tail})"
    return row["role"]


def catalog_roles(catalog):
    """Merge each role with its tier settings. A role entry can override a tier value."""
    out = []
    for role in catalog["roles"]:
        merged = dict(catalog["tiers"][role["tier"]])
        merged.update({k: v for k, v in role.items() if k in merged})
        merged.update({"name": role["name"], "plane": role["plane"], "id": role["id"],
                       "tier": role["tier"], "scope": role.get("scope", "/")})
        out.append(merged)
    return out


def iso_hours(duration):
    """Hours in a simple ISO 8601 duration such as PT4H or P30D."""
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?", duration)
    if not m:
        raise ValueError(f"unsupported duration {duration}")
    d, h, mi = (int(x) if x else 0 for x in m.groups())
    return d * 24 + h + mi / 60


def finding(fid, severity, target, detail, fix):
    return {"id": fid, "severity": severity, "target": target, "detail": detail, "fix": fix}


def sort_findings(findings):
    return sorted(findings, key=lambda f: (SEVERITY_ORDER[f["severity"]], f["id"], f["target"], f["detail"]))


def severity_counts(findings):
    parts = []
    for sev in SEVERITY_ORDER:
        n = sum(1 for f in findings if f["severity"] == sev)
        if n:
            parts.append(f"{n} {sev.lower()}")
    return ", ".join(parts)


def print_table(rows, headers):
    widths = [max(len(str(r[i])) for r in [headers] + rows) for i in range(len(headers))]
    line = lambda r: "  ".join(str(c).ljust(w) for c, w in zip(r, widths)).rstrip()
    print(line(headers))
    print("  ".join("-" * w for w in widths))
    for r in rows:
        print(line(r))


def print_findings(findings):
    print_table([(f["severity"], f["id"], f["target"], f["detail"]) for f in findings],
                ["SEVERITY", "CHECK", "TARGET", "DETAIL"])
