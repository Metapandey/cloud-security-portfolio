"""Shared helpers for the modernisation checks. Standard library only."""
import csv
import json


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def yes(value):
    return str(value).strip().lower() in ("yes", "true", "1", "y")


def split(text):
    return [part.strip() for part in (text or "").split(";") if part.strip()]


def report(findings, title):
    """Print findings by severity and return 1 when any BLOCKER exists, else 0."""
    order = {"BLOCKER": 0, "WARN": 1, "INFO": 2}
    findings = sorted(findings, key=lambda f: (order[f[0]], f[1]))
    print(title)
    print("-" * len(title))
    for severity, subject, message in findings:
        print(f"{severity:<8} {subject:<22} {message}")
    counts = {key: sum(1 for f in findings if f[0] == key) for key in order}
    print()
    print(f"{counts['BLOCKER']} blocker(s), {counts['WARN']} warning(s), {counts['INFO']} note(s)")
    return 1 if counts["BLOCKER"] else 0
