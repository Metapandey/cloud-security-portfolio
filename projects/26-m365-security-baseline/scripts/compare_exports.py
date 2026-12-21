#!/usr/bin/env python3
"""Compare two settings exports and show what drifted against the baseline.

Usage, from the project folder:
    compare_exports.py STANDARD OLD_EXPORT NEW_EXPORT

For each control it shows the status in both exports (exceptions are ignored here, so a setting that was
changed shows up even when an exception hides the failure), and the setting value before and after.
REGRESSED means PASS became FAIL. IMPROVED means FAIL became PASS. CHANGED means the setting moved but the
status did not. Standard library only. Exit code is 1 when anything regressed, so a schedule can alert on it.
"""
import json
import sys

import check_baseline as cb


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    std, old, new = (json.load(open(p, encoding="utf-8")) for p in argv)
    rows, regressed = [], 0
    for c in std["controls"]:
        s_old, _ = cb.evaluate(c, old)
        s_new, _ = cb.evaluate(c, new)
        paths = c["rule"].get("paths") or [c["path"]]
        before = "; ".join(cb.short(cb.lookup(old, p)[1]) for p in paths)
        after = "; ".join(cb.short(cb.lookup(new, p)[1]) for p in paths)
        if s_old == "PASS" and s_new == "FAIL":
            change = "REGRESSED"
            regressed += 1
        elif s_old == "FAIL" and s_new == "PASS":
            change = "IMPROVED"
        elif before != after:
            change = "CHANGED"
        else:
            continue
        text = f"{before} -> {after}"
        rows.append([c["id"], c["severity"], s_old, s_new, change, text if len(text) <= 90 else text[:87] + "..."])
    print(f"old: {old['tenant']['collected']}   new: {new['tenant']['collected']}\n")
    if rows:
        print(cb.table(rows, ["CONTROL", "SEVERITY", "BEFORE", "AFTER", "CHANGE", "SETTING"]))
    else:
        print("no baseline setting changed")
    n = lambda k: sum(1 for r in rows if r[4] == k)
    print(f"\n{n('REGRESSED')} regressed, {n('IMPROVED')} improved, {n('CHANGED')} changed")
    return 1 if regressed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
