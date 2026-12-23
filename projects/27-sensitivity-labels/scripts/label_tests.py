#!/usr/bin/env python3
"""Run the label test cases against the label standard, or print them as a sheet for a lab tenant.

Usage, from the project folder:
    label_tests.py STANDARD CASES [--json FILE]       # simulate every case and compare with the expectation
    label_tests.py STANDARD CASES --sheet FILE.md     # write a manual test sheet for a lab tenant

What this is: a model of the rules in config/label-standard.json (default label, mandatory labeling,
downgrade justification, auto-labeling rules and precedence, email inheritance, sharing limits). It
tells you whether the standard gives the answers the business signed off. It is NOT Microsoft Purview.
Only the same cases run by hand in a lab tenant, with the sheet this tool writes, show what the tenant
does.

Sensitive information is found with a regular expression, a checksum where the type has one (payment
cards) and supporting words within 300 characters. A match with no supporting words has confidence 65.
A match with supporting words has confidence 85. Only matches at or above the rule's confidence count.

Results: PASS, FAIL, KNOWN GAP (the model does not meet the expectation and the case says why) and
GAP CLOSED (a known gap that now passes, so the note should be removed). The exit code is 1 when any case
is FAIL. Standard library only.
"""
import argparse
import json
import re
import sys

PROXIMITY = 300


# ---------------------------------------------------------------- model

class Model:
    def __init__(self, std):
        self.std = std
        self.labels = {l["name"]: l for l in std["taxonomy"]}
        self.parents = {l["parent"] for l in std["taxonomy"] if l["parent"]}
        self.policies = {p["group"]: p for p in std["publishing"]["policies"]}
        self.sits = {s["id"]: s for s in std["sensitiveInfoTypes"]}

    def prio(self, name):
        return self.labels[name]["priority"]

    def tier(self, name):
        return self.labels[name]["tier"]

    def policy_for(self, user):
        return self.policies.get(user.get("group"))

    def available(self, policy):
        if policy is None:
            return set()
        return set(self.labels) if policy["labels"] == "all" else set(policy["labels"])

    # -- sensitive information
    @staticmethod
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

    def detect(self, sit_id, text):
        """Return the confidence of every valid match of the type in the text."""
        sit = self.sits[sit_id]
        found = []
        for m in re.finditer(sit["pattern"], text):
            if sit.get("luhn") and not self.luhn_ok(m.group(0)):
                continue
            lo, hi = max(0, m.start() - PROXIMITY), min(len(text), m.end() + PROXIMITY)
            window = text[lo:hi].lower()
            has_words = any(re.search(r"\b" + re.escape(k) + r"\b", window) for k in sit["keywords"])
            found.append(85 if has_words else 65)
        return found

    def auto_label(self, text):
        """Return the labels that the enforcing auto-labeling rules would apply to this text."""
        hits = []
        for rule in self.std["autoLabeling"]:
            if rule["mode"] != "Enable":
                continue
            matches = [c for c in self.detect(rule["sit"], text) if c >= rule["minConfidence"]]
            if len(matches) >= rule["minCount"]:
                hits.append(rule["label"])
        return hits

    # -- actions
    def simulate(self, case):
        act, user = case["action"], case.get("user", {})
        policy = self.policy_for(user)
        fn = getattr(self, "do_" + act, None)
        if fn is None:
            raise ValueError(f"unknown action {act}")
        return fn(case, policy)

    def do_create(self, case, policy):
        if policy is None:
            return {"label": None, "outcome": "unlabelled"}
        return {"label": policy["defaultLabel"], "outcome": "labelled"}

    def do_edit_unlabelled(self, case, policy):
        if policy is not None and policy["mandatory"]:
            return {"label": None, "outcome": "prompt_for_label"}
        return {"label": None, "outcome": "unlabelled"}

    def do_scan(self, case, policy):
        existing = case.get("existingLabel")
        text = case.get("content", "") if case.get("hasTextLayer", True) else ""
        hits = self.auto_label(text)
        if not hits:
            return {"label": existing, "outcome": "no_match"}
        best = max(hits, key=self.prio)
        if existing and self.prio(existing) >= self.prio(best):
            return {"label": existing, "outcome": "kept_existing"}
        return {"label": best, "outcome": "labelled"}

    def do_downgrade(self, case, policy):
        old, new = case["from"], case["to"]
        if new not in self.available(policy):
            return {"label": old, "outcome": "label_not_available"}
        if new in self.parents:
            return {"label": old, "outcome": "label_not_applicable"}
        if self.prio(new) < self.prio(old):
            if policy["requireDowngradeJustification"]:
                if (case.get("justification") or "").strip():
                    return {"label": new, "outcome": "allowed_logged"}
                return {"label": old, "outcome": "justification_required"}
        return {"label": new, "outcome": "allowed"}

    def do_attach_email(self, case, policy):
        own = case.get("emailLabel") or (policy["defaultLabel"] if policy else None)
        best = max(case["attachments"], key=self.prio)
        if policy is None or not policy["emailInheritAttachmentLabel"]:
            return {"label": own, "outcome": "not_inherited"}
        if own is None or self.prio(best) > self.prio(own):
            return {"label": best, "outcome": "inherited"}
        return {"label": own, "outcome": "kept"}

    def do_share(self, case, policy):
        label, dest, rules = case["label"], case["destination"], self.std["sharingRules"]
        tier, enc = self.tier(label), self.labels[label].get("encryption") or {}
        if enc.get("type") == "userDefined" and dest != "anyone_link":
            return {"label": label, "outcome": "allow" if case.get("recipientNamed") else "block"}
        if dest == "internal":
            out = "allow"
        elif dest == "anyone_link":
            out = "allow" if tier <= rules["anyoneLinkMaxTier"] else "block"
        elif dest == "external_guest":
            domains = {r["who"] for r in enc.get("rights", [])}
            if tier <= rules["externalRecipientMaxTier"]:
                out = "allow"
            elif label in rules["externalNamedDomainLabels"] and case.get("recipientDomain") in domains:
                out = "allow"
            else:
                out = "block"
        elif dest == "unmanaged_device":
            out = rules["unmanagedDevice"][str(tier)]
        else:
            raise ValueError(f"unknown destination {dest}")
        return {"label": label, "outcome": out}


# ---------------------------------------------------------------- running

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
        out.append({"id": c["id"], "title": c["title"], "action": c["action"], "status": status,
                    "got": got, "expect": c["expect"], "detail": detail, "knownGap": c.get("knownGap", "")})
    return out


def table(rows, headers):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = lambda r: "  ".join(str(x).ljust(w) for x, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in rows])


def render(results):
    rows = [[r["id"], r["status"], r["action"], f"{r['got']['label'] or '-'} / {r['got']['outcome']}", r["title"]]
            for r in results]
    out = [table(rows, ["CASE", "STATUS", "ACTION", "LABEL / OUTCOME", "TITLE"])]
    notes = [[r["id"], r["detail"] or "matches"] + [r["knownGap"]] for r in results if r["status"] in ("FAIL", "KNOWN GAP", "GAP CLOSED")]
    if notes:
        out += ["", table(notes, ["CASE", "DETAIL", "KNOWN GAP NOTE"])]
    n = lambda s: sum(1 for r in results if r["status"] == s)
    out += ["", f"{n('PASS')} pass, {n('FAIL')} fail, {n('KNOWN GAP')} known gap, {n('GAP CLOSED')} gap closed"]
    return "\n".join(out)


def sheet(std, cases):
    names = {l["name"]: l["displayName"] if not l["parent"] else f"{l['parent']} / {l['displayName']}" for l in std["taxonomy"]}
    show = lambda v: names.get(v, v) if v else "no label"
    md = ["# Lab test sheet for sensitivity labels", "",
          "Run each case in a lab tenant with a test user in the group named in the case. Write what happened in",
          "the Actual column and mark Pass or Fail. A case that fails is a finding, not a mistake in the sheet:",
          "either the tenant is not set to the standard, or the standard needs a decision.", "",
          "| Case | Test | Steps | Expected | Actual | Pass |", "|---|---|---|---|---|---|"]
    for c in cases:
        e = c["expect"]
        expected = f"{show(e.get('label'))}; {e['outcome'].replace('_', ' ')}" if "label" in e else e["outcome"].replace("_", " ")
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
