"""Shared helpers for the domain controller migration checks. Standard library only."""
import csv
import json
import re
from datetime import datetime, timezone

ROLES = ["Schema master", "Domain naming master", "PDC emulator", "RID master", "Infrastructure master"]


def load_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def load_json(path):
    with open(path, encoding="utf-8-sig") as fh:
        return json.load(fh)


def parse_time(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def os_year(os_name):
    """Return the release year in a name such as 'Windows Server 2012 R2', or 0 if none."""
    match = re.search(r"(20\d\d)", os_name or "")
    return int(match.group(1)) if match else 0


def split_roles(text):
    return [part.strip() for part in (text or "").split(";") if part.strip()]


def unread(dc):
    """Facts Get-DcInventory.ps1 could not read from this DC. Inventories without the column count as complete."""
    return split_roles(dc.get("collect_errors"))


def yes(value):
    return str(value).strip().lower() in ("yes", "true", "1", "y")


def report(findings, title):
    """Print findings sorted by severity and return the exit code (1 when any BLOCKER)."""
    order = {"BLOCKER": 0, "WARN": 1, "INFO": 2}
    findings = sorted(findings, key=lambda f: (order[f[0]], f[1]))
    print(title)
    print("-" * len(title))
    for severity, subject, message in findings:
        print(f"{severity:<8} {subject:<10} {message}")
    counts = {key: sum(1 for f in findings if f[0] == key) for key in order}
    print()
    print(f"{counts['BLOCKER']} blocker(s), {counts['WARN']} warning(s), {counts['INFO']} note(s)")
    return 1 if counts["BLOCKER"] else 0
