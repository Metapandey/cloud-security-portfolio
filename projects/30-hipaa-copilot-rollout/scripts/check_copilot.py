#!/usr/bin/env python3
"""Check a tenant export against the Copilot rollout standard, with an exception register.

Usage, from the project folder:
    check_copilot.py STANDARD EXPORT [--exceptions FILE.csv] [--as-of YYYY-MM-DD]
                     [--markdown FILE] [--json FILE] [--fail-on Critical|High|Medium|Low]

Statuses:
    PASS         the setting meets the standard
    FAIL         it does not, and no valid exception covers it
    EXCEPTION    it does not, and a valid exception covers it (still open risk, still outside the score)
    NOT CHECKED  the export has no value, so the control is left out of the score

Every control carries its own test (path, op, value) in the standard, so there is one place to change a
rule. An exception needs every field, an end date inside the allowed period and a control that is not
Critical. Exit code 0, or 1 with --fail-on when a control at that severity or above fails.
Standard library only.
"""
import argparse
import csv
import datetime as dt
import json
import sys

ORDER = ["Critical", "High", "Medium", "Low"]
MISSING = object()


def lookup(export, path):
    value = export
    for key in path.split("."):
        if not isinstance(value, dict) or key not in value:
            return MISSING
        value = value[key]
    return value


def evaluate(test, value, std):
    """Return (passed, evidence)."""
    op, want = test["op"], test["value"]
    if op == "is":
        # True == 1 in Python, so compare the type as well.
        return type(value) is type(want) and value == want, f"{test['path']} is {value}, expected {want}"
    if op == "max":
        return value <= want, f"{test['path']} is {value}, at most {want}"
    if op == "min":
        return value >= want, f"{test['path']} is {value}, at least {want}"
    if op == "has":
        gone = [w for w in want if w not in value]
        return not gone, "missing " + ", ".join(gone) if gone else "all present"
    if op == "lacks":
        extra = [w for w in want if w in value]
        return not extra, "should not have " + ", ".join(extra) if extra else "none of the forbidden values"
    if op == "has_types":
        gone = [s["name"] for s in std["sensitiveInfoTypes"] if s["name"] not in value]
        return not gone, "missing " + ", ".join(gone) if gone else "all types exist"
    if op == "enforced":
        bad = []
        if value.get("mode") != "Enable":
            bad.append(f"mode {value.get('mode')}")
        if value.get("scope") != "All":
            bad.append(f"scope {value.get('scope')}")
        if want and value.get("confidence", 0) < want:
            bad.append(f"confidence {value.get('confidence')} below {want}")
        return not bad, "; ".join(bad) or "enforced for all users"
    raise ValueError(f"unknown op {op}")


OPS = ("is", "max", "min", "has", "lacks", "has_types", "enforced")


def load_exceptions(path):
    if not path:
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def judge_exception(row, std, controls, as_of):
    pol = std["exceptionPolicy"]
    problems = [f"{f} is empty" for f in pol["requiredFields"] if not (row.get(f) or "").strip()]
    control = controls.get(row.get("control_id", ""))
    if control is None:
        problems.append("unknown control")
    elif control["severity"] in pol["blockedSeverities"]:
        problems.append(f"{control['severity']} controls cannot have an exception")
    try:
        start, end = dt.date.fromisoformat(row["approved_on"]), dt.date.fromisoformat(row["expires_on"])
    except (KeyError, TypeError, ValueError):
        return "INVALID", problems + ["dates are not valid"]
    if end < start or (end - start).days > pol["maxDays"]:
        problems.append(f"lasts {(end - start).days} days, allowed 0 to {pol['maxDays']}")
    if start > as_of:
        problems.append("not approved yet")
    if problems:
        return "INVALID", problems
    if end < as_of:
        return "EXPIRED", [f"expired on {end}"]
    left = (end - as_of).days
    return "ACTIVE", [f"expires in {left} days"] if left <= pol["warnDays"] else []


def run(std, export, exceptions, as_of):
    controls = {c["id"]: c for c in std["controls"]}
    register = []
    for row in exceptions:
        state, notes = judge_exception(row, std, controls, as_of)
        register.append({**row, "state": state, "notes": notes})
    findings = []
    for c in std["controls"]:
        value = lookup(export, c["test"]["path"])
        note = ""
        if value is MISSING:
            status, evidence = "NOT CHECKED", f"{c['test']['path']} is not in the export"
        else:
            ok, evidence = evaluate(c["test"], value, std)
            status = "PASS" if ok else "FAIL"
        for r in register:
            if r["control_id"] != c["id"]:
                continue
            if status == "PASS" and r["state"] == "ACTIVE":
                r["state"], r["notes"] = "STALE", ["the control passes, remove the exception"]
            elif status == "FAIL" and r["state"] == "ACTIVE":
                status, note = "EXCEPTION", f"{r['exception_id']} until {r['expires_on']}, owner {r['owner']}"
            elif status == "FAIL":
                note = f"{r['exception_id']} does not apply: {'; '.join(r['notes'])}"
        findings.append({**{k: c[k] for k in ("id", "area", "title", "severity", "fix", "owner")},
                         "status": status, "evidence": evidence, "note": note})
    return findings, register


def score(std, findings):
    weight = std["scoring"]["severityWeight"]

    def pct(items):
        items = [f for f in items if f["status"] != "NOT CHECKED"]
        total = sum(weight[f["severity"]] for f in items)
        return round(100 * sum(weight[f["severity"]] for f in items if f["status"] == "PASS") / total, 1) if total else None

    overall = pct(findings)
    if overall is None:
        return None, "Not rated", {a: None for a in std["areas"]}
    rating = next(r["label"] for r in std["scoring"]["ratings"] if overall >= r["min"])
    return overall, rating, {a: pct([f for f in findings if f["area"] == a]) for a in std["areas"]}


def table(rows, headers):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = lambda r: "  ".join(str(x).ljust(w) for x, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in rows])


def render(std, export, as_of, findings, register):
    overall, rating, areas = score(std, findings)
    out = [f"{export['tenant']['name']}, checked as of {as_of}", "",
           table([[f["id"], f["severity"], f["status"], f["title"]] for f in findings], ["CONTROL", "SEVERITY", "STATUS", "TITLE"]), "",
           table([[f["id"], f["evidence"]] for f in findings if f["status"] != "PASS"] or [["-", "none"]], ["CONTROL", "EVIDENCE"]), "",
           table([[a, std["areas"][a], "n/a" if s is None else s] for a, s in areas.items()], ["AREA", "NAME", "SCORE"])]
    if register:
        out += ["", table([[r["exception_id"], r["control_id"], r["state"], "; ".join(r["notes"]) or "ok"] for r in register],
                          ["EXCEPTION", "CONTROL", "STATE", "DETAIL"])]
    n = lambda s: sum(f["status"] == s for f in findings)
    out += ["", f"{n('PASS')} pass, {n('FAIL')} fail, {n('EXCEPTION')} exception, {n('NOT CHECKED')} not checked",
            f"rollout standard score {overall} ({rating})"]
    return "\n".join(out)


def markdown(std, export, as_of, findings, register):
    overall, rating, _ = score(std, findings)
    md = [f"# Copilot rollout report: {export['tenant']['name']}", "", f"Checked as of {as_of}. Score {overall} ({rating}).", "",
          "| Control | Severity | Status | Evidence | Fix | Owner |", "|---|---|---|---|---|---|"]
    md += [f"| {f['id']} {f['title']} | {f['severity']} | {f['status']} | {f['evidence']} {f['note']} | {f['fix']} | {f['owner']} |"
           for f in findings if f["status"] != "PASS"]
    md += ["", "| Exception | Control | State | Detail |", "|---|---|---|---|"]
    md += [f"| {r['exception_id']} | {r['control_id']} | {r['state']} | {'; '.join(r['notes']) or 'ok'} |" for r in register]
    return "\n".join(md) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("export")
    ap.add_argument("--exceptions")
    ap.add_argument("--as-of")
    ap.add_argument("--markdown")
    ap.add_argument("--json")
    ap.add_argument("--fail-on", choices=ORDER)
    a = ap.parse_args(argv)
    std = json.load(open(a.standard, encoding="utf-8"))
    export = json.load(open(a.export, encoding="utf-8"))
    as_of = dt.date.fromisoformat(a.as_of) if a.as_of else dt.date.today()
    findings, register = run(std, export, load_exceptions(a.exceptions), as_of)
    print(render(std, export, as_of, findings, register))
    if a.markdown:
        with open(a.markdown, "w", encoding="utf-8") as fh:
            fh.write(markdown(std, export, as_of, findings, register))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"asOf": str(as_of), "findings": findings, "register": register}, fh, indent=2)
    if a.fail_on:
        limit = ORDER.index(a.fail_on)
        return int(any(f["status"] == "FAIL" and ORDER.index(f["severity"]) <= limit for f in findings))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
