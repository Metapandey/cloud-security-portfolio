#!/usr/bin/env python3
"""Run the DLP test cases against the DLP standard, or print them as a sheet for a lab tenant.

Usage, from the project folder:
    dlp_tests.py STANDARD CASES [--json FILE]       # simulate every case and compare with the expectation
    dlp_tests.py STANDARD CASES --sheet FILE.md     # write a manual test sheet for a lab tenant

What this is: a model of the rules in config/dlp-standard.json (locations, audience, sensitive information
types, counts, confidence, labels, override and test mode). It tells you whether the standard gives the
answers the business signed off. It is NOT Microsoft Purview. Only the same cases run by hand in a lab
tenant, with the sheet this tool writes, show what the tenant does.

Sensitive information is found with a regular expression, a checksum where the type has one (payment
cards) and supporting words within 300 characters. A match with no supporting words has confidence 65.
A match with supporting words has confidence 85. Only matches at or above the rule's confidence count.
The model assumes that a policy in test mode blocks nothing and raises no alert.

Outcomes: blocked, blocked_override_available, allowed_override_logged, allowed_with_tip, audit_only, allowed.
Results: PASS, FAIL, KNOWN GAP (the model does not meet the expectation and the case says why) and
GAP CLOSED (a known gap that now passes, so the note should be removed). The exit code is 1 when any case
is FAIL. Standard library only.
"""
import argparse
import json
import re
import sys

PROXIMITY = 300
RANK = {"audit": 1, "tip": 2, "block_override": 3, "block": 4}
SEVERITY = {"Low": 1, "Medium": 2, "High": 3}
LOCATIONS = {"send_email": "Exchange", "share_file": "SharePoint", "teams_message": "Teams", "onedrive_file": "OneDrive"}


def luhn_ok(text):
    digits = [int(c) for c in re.sub(r"\D", "", text)]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
    return total % 10 == 0


class Model:
    def __init__(self, std):
        self.std = std
        self.sits = {s["id"]: s for s in std["sensitiveInfoTypes"]}

    def detect(self, sit_id, text):
        """Return the confidence of every valid match of the type in the text."""
        sit = self.sits[sit_id]
        found = []
        for m in re.finditer(sit["pattern"], text):
            if sit.get("luhn") and not luhn_ok(m.group(0)):
                continue
            lo, hi = max(0, m.start() - PROXIMITY), min(len(text), m.end() + PROXIMITY)
            window = text[lo:hi].lower()
            has_words = any(re.search(r"\b" + re.escape(k) + r"\b", window) for k in sit["keywords"])
            found.append(85 if has_words else 65)
        return found

    def matches(self, rule, case):
        if rule["audience"] not in ("any", case["audience"]):
            return False
        if "label" in rule:
            return case.get("label") == rule["label"]
        text = case.get("content", "") if case.get("hasTextLayer", True) else ""
        n = sum(1 for c in self.detect(rule["sit"], text) if c >= rule["minConfidence"])
        return n >= rule["minCount"] and n <= rule.get("maxCount", 10 ** 9)

    @staticmethod
    def effective(action, mode):
        if mode == "Enable":
            return action
        return "tip" if mode == "TestWithNotifications" and action in ("tip", "block", "block_override") else "audit"

    def simulate(self, case):
        loc = LOCATIONS[case["action"]]
        hits = []
        for p in self.std["dlpPolicies"]:
            if loc not in p["locations"]:
                continue
            mode = case.get("mode") or p["mode"]
            for r in p["rules"]:
                if self.matches(r, case):
                    hits.append((r, mode, self.effective(r["action"], mode)))
        if not hits:
            return {"outcome": "allowed", "alert": None, "rules": []}
        best = max(hits, key=lambda h: RANK[h[2]])[2]
        if best == "block":
            outcome = "blocked"
        elif best == "block_override":
            outcome = "allowed_override_logged" if (case.get("justification") or "").strip() else "blocked_override_available"
        elif best == "tip":
            outcome = "allowed_with_tip"
        else:
            outcome = "audit_only"
        alerts = [h[0]["severity"] for h in hits if h[1] == "Enable" and h[0].get("alert") and h[2] != "audit"]
        alert = max(alerts, key=lambda s: SEVERITY[s]) if alerts else None
        return {"outcome": outcome, "alert": alert, "rules": sorted(h[0]["id"] for h in hits)}


def judge(case, got):
    expect = case["expect"]
    wrong = [f"{k} expected {expect[k]}, got {got.get(k)}" for k in expect if got.get(k) != expect[k]]
    gap = case.get("knownGap")
    if not wrong:
        return ("GAP CLOSED" if gap else "PASS"), ""
    return ("KNOWN GAP" if gap else "FAIL"), "; ".join(wrong)


def run(std, cases):
    model = Model(std)
    out = []
    for c in cases:
        got = model.simulate(c)
        status, detail = judge(c, got)
        out.append({"id": c["id"], "title": c["title"], "action": c["action"], "audience": c["audience"], "status": status,
                    "got": got, "expect": c["expect"], "detail": detail, "knownGap": c.get("knownGap", "")})
    return out


def table(rows, headers):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = lambda r: "  ".join(str(x).ljust(w) for x, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in rows])


def render(results):
    rows = [[r["id"], r["status"], r["action"], r["audience"], r["got"]["outcome"], r["got"]["alert"] or "-", r["title"]]
            for r in results]
    out = [table(rows, ["CASE", "STATUS", "ACTION", "AUDIENCE", "OUTCOME", "ALERT", "TITLE"])]
    notes = [[r["id"], r["detail"] or "matches", r["knownGap"]] for r in results if r["status"] in ("FAIL", "KNOWN GAP", "GAP CLOSED")]
    if notes:
        out += ["", table(notes, ["CASE", "DETAIL", "KNOWN GAP NOTE"])]
    n = lambda s: sum(1 for r in results if r["status"] == s)
    out += ["", f"{n('PASS')} pass, {n('FAIL')} fail, {n('KNOWN GAP')} known gap, {n('GAP CLOSED')} gap closed"]
    return "\n".join(out)


def sheet(std, cases):
    md = ["# Lab test sheet for DLP", "",
          "Run each case in a lab tenant with a test user. Use a lab mailbox, a test site and a test team, and send",
          "only to a mailbox you own in another domain. Write what happened in the Actual column and mark Pass or",
          "Fail. A case that fails is a finding, not a mistake in the sheet: either the tenant is not set to the",
          "standard, or the standard needs a decision. Policies in test mode behave differently, so say which mode",
          "was on.", "",
          "| Case | Test | Steps | Expected | Actual | Pass |", "|---|---|---|---|---|---|"]
    for c in cases:
        e = c["expect"]
        expected = e["outcome"].replace("_", " ") + (f"; alert {e['alert']}" if e.get("alert") else "; no alert")
        note = f" Known gap: {c['knownGap']}" if c.get("knownGap") else ""
        md.append(f"| {c['id']} | {c['title']} | {c['steps']}{note} | {expected} | | |")
    return "\n".join(md) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("cases")
    ap.add_argument("--json")
    ap.add_argument("--sheet")
    a = ap.parse_args(argv)
    std = json.load(open(a.standard, encoding="utf-8"))
    cases = json.load(open(a.cases, encoding="utf-8"))["cases"]
    if a.sheet:
        open(a.sheet, "w", encoding="utf-8").write(sheet(std, cases))
        print(f"wrote {a.sheet} with {len(cases)} cases")
        return 0
    results = run(std, cases)
    print(render(results))
    if a.json:
        json.dump(results, open(a.json, "w"), indent=2)
    return 1 if any(r["status"] == "FAIL" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
