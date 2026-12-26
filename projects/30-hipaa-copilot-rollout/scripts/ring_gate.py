#!/usr/bin/env python3
"""Decide if each rollout ring may hand over to the next one.

Usage, from the project folder:
    ring_gate.py STANDARD METRICS.csv

GO      every gate is met, so the next ring may start
HOLD    at least one gate is not met, and the reasons are listed
WAIT    an earlier ring is not GO, or the ring has not started

A ring never overtakes an earlier one. An empty or non-numeric value holds the ring, because an unknown
number must not look like a pass. Exit code 0. Standard library only.
"""
import csv
import json
import sys

GATES = [
    ("days_in_ring", "minDaysInRing", "min", "days in the ring"),
    ("lab_cases_failed", "maxLabCasesFailed", "max", "failed lab cases"),
    ("phi_leaks", "maxPhiLeaks", "max", "PHI leaks"),
    ("open_high_findings", "maxOpenHighFindings", "max", "open High or Critical findings"),
    ("prompt_blocks_reviewed_pct", "minPromptBlocksReviewedPct", "min", "percent of blocks reviewed"),
    ("trained_pct", "minTrainedPct", "min", "percent of users trained"),
    ("support_tickets_open", "maxSupportTicketsOpen", "max", "open support tickets"),
]


def decide(gates, rows):
    out, blocked_by = [], None
    for row in rows:
        why = []
        for col, key, kind, text in GATES:
            try:
                value = float(row[col])
            except (KeyError, TypeError, ValueError):
                why.append(f"{text} unknown")
                continue
            if (kind == "min" and value < gates[key]) or (kind == "max" and value > gates[key]):
                why.append(f"{value:g} {text}, needs {'at least' if kind == 'min' else 'at most'} {gates[key]}")
        if blocked_by:
            result, why = "WAIT", [f"{blocked_by} is not GO"]
        else:
            result = "HOLD" if why else "GO"
        if result != "GO" and not blocked_by:
            blocked_by = row["ring"]
        out.append({"ring": row["ring"], "name": row["name"], "users": row["users"], "result": result, "why": why})
    return out


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    std = json.load(open(argv[0], encoding="utf-8"))
    with open(argv[1], newline="", encoding="utf-8") as fh:
        res = decide(std["ringGates"], list(csv.DictReader(fh)))
    print(f"{'RING':<6}{'USERS':<7}{'RESULT':<8}NAME")
    for r in res:
        print(f"{r['ring']:<6}{r['users']:<7}{r['result']:<8}{r['name']}")
        for w in r["why"]:
            print(f"{'':<21}- {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
