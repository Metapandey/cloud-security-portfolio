"""Shared helpers for the project 24 scripts. Standard library only."""
import csv
import json
import os
import re
from datetime import datetime, timedelta, timezone

SEVERITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def parse_time(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def fmt_time(moment):
    return moment.strftime("%Y-%m-%d %H:%MZ")


def parse_duration(text):
    """'60m', '4h' or '14d' to a timedelta. Same spelling as a KQL timespan literal."""
    match = re.fullmatch(r"(\d+)([mhd])", str(text))
    if not match:
        raise ValueError(f"bad duration: {text}")
    unit = {"m": "minutes", "h": "hours", "d": "days"}[match.group(2)]
    return timedelta(**{unit: int(match.group(1))})


def load_watchlist(directory, name, column):
    """Lower-cased values of one column of a watchlist CSV. Missing file gives an empty set."""
    path = os.path.join(directory, name)
    if not os.path.exists(path):
        return set()
    with open(path, newline="", encoding="utf-8") as handle:
        return {row[column].strip().lower() for row in csv.DictReader(handle) if row.get(column)}


def watchlists(directory):
    return {
        "break_glass": load_watchlist(directory, "break-glass-accounts.csv", "UserPrincipalName"),
        "approved_apps": load_watchlist(directory, "approved-apps.csv", "AppId"),
        "privileged": load_watchlist(directory, "privileged-accounts.csv", "UserPrincipalName"),
    }


def detection(std, det_id):
    for det in std["detections"]:
        if det["id"] == det_id:
            return det
    raise KeyError(det_id)


def resolve(std, value):
    """A parameter written as '@name' points at a top-level list in the standard."""
    if isinstance(value, str) and value.startswith("@"):
        return std[value[1:]]
    return value


def params(std, det_id):
    det = detection(std, det_id)
    return {key: resolve(std, value) for key, value in det["params"].items()}


def print_table(headers, rows):
    widths = [max(len(str(x)) for x in [h] + [r[i] for r in rows]) for i, h in enumerate(headers)]
    line = "  ".join(h.ljust(w) for h, w in zip(headers, widths))
    print(line.rstrip())
    print("  ".join("-" * w for w in widths).rstrip())
    for row in rows:
        print("  ".join(str(c).ljust(w) for c, w in zip(row, widths)).rstrip())
