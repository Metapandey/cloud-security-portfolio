#!/usr/bin/env python3
"""Model what Copilot would and would not surface, before and after the cleanup, and write a lab sheet.

Usage, from the project folder:
    probe_runner.py STANDARD INVENTORY PROBES                 # run every probe in three states
    probe_runner.py STANDARD INVENTORY PROBES --sheet FILE.md # also write a manual test sheet for a lab tenant
    probe_runner.py STANDARD INVENTORY PROBES --state now     # one state only: now, interim or after

What this is: a model of the design, not of Copilot. It answers one question: given who can open a file,
its label and whether the site is hidden, would the file appear in the answer for this person? It does NOT
call Microsoft 365 Copilot. Only the lab sheet, run by hand with a test user and synthetic files, shows what
a tenant does.

The rule behind the model is the one Microsoft documents: Copilot answers from what the signed-in person
can already open. On top of that, a file with a label in labels.copilotExcluded is left out, and so is a
site with Restricted Content Discovery on.

Three states:
    now      the inventory as given
    interim  Restricted Content Discovery on for SharePoint and Teams sites in the tiers in interim.tiers (a person
             who opened the file recently still gets it), and Anyone links removed on OneDrive
    after    the permanent fixes applied to the tiers in fix.tiers (Restricted Content Discovery as in the inventory)

Each probe says what should happen (intent: surface or not_surface). A probe result is
    PASS    what happened is what should happen
    LEAK    the file surfaced and should not have
    MISS    the file did not surface and should have
    GAP     the result still differs in the after state, and the probe is on the known gap list
    CLOSED  a known gap that no longer differs: take it off the list
The exit code is 1 when an after-state result is LEAK or MISS without a known gap, or when a gap is CLOSED.
Standard library only.
"""
import argparse
import json
import sys

import exposure as ex

STATES = ["now", "interim", "after"]


def site_tiers(std, rows):
    return {r["site_url"]: ex.score_site(std, r)["tier"] for r in rows}


def site_workloads(rows):
    return {r["site_url"]: r["workload"] for r in rows}


def can_open(persona, item):
    for tok in item["audience"]:
        if tok in ("Everyone", "CompanyLink"):
            if persona["kind"] == "employee":
                return True
        elif tok == "AnyoneLink":
            return True
        elif tok == "GuestInvited":
            if persona["kind"] == "guest" and item["site"] in persona.get("guestOf", []):
                return True
        elif tok in persona.get("groups", []):
            return True
    return False


def item_in_state(std, tiers, workloads, item, state, persona_id):
    """Return a copy of the item as it would be in the state, plus whether its site is hidden."""
    it = dict(item)
    it["audience"] = list(item["audience"])
    hidden = False
    tier = tiers[item["site"]]
    if state == "interim" and tier in std["interim"]["tiers"]:
        if workloads[item["site"]] in std["interim"]["workloads"]:
            # Restricted Content Discovery still lets a person get a file they own or opened recently.
            hidden = persona_id not in it.get("recentlyOpenedBy", [])
        else:
            it["audience"] = [t for t in it["audience"] if t != "AnyoneLink"]
    if state == "after" and tier in std["fix"]["tiers"]:
        kept = []
        for tok in it["audience"]:
            if tok in ("Everyone", "CompanyLink") and it.get("publicCopy"):
                kept.append("Everyone")
            elif tok in ("Everyone", "CompanyLink", "AnyoneLink"):
                kept.append(it["ownerGroup"])
            elif tok == "GuestInvited" and not it.get("guestApproved"):
                continue
            else:
                kept.append(tok)
        it["audience"] = sorted(set(kept))
        if not it["label"] and it["sensitivity"] != "none" and it.get("detected", True):
            it["label"] = std["labels"]["forHighSensitivity"] if it["sensitivity"] == "high" else std["labels"]["forNormalSensitivity"]
    return it, hidden


def surfaces(std, persona, item, hidden):
    if hidden:
        return False
    if not can_open(persona, item):
        return False
    if item["label"] in std["labels"]["copilotExcluded"]:
        return False
    return True


def run(std, rows, probes):
    tiers = site_tiers(std, rows)
    workloads = site_workloads(rows)
    results = []
    for case in probes["cases"]:
        persona = probes["personas"][case["persona"]]
        per_state = {}
        for state in STATES:
            it, hidden = item_in_state(std, tiers, workloads, case["item"], state, case["persona"])
            got = surfaces(std, persona, it, hidden)
            want = case["intent"] == "surface"
            if got == want:
                status = "PASS"
            else:
                status = "LEAK" if got else "MISS"
            per_state[state] = {"status": status, "surfaced": got, "label": it["label"], "hidden": hidden}
        gap = case.get("knownGap")
        raw = per_state["after"]["status"]
        if gap:
            per_state["after"]["status"] = "GAP" if raw in ("LEAK", "MISS") else "CLOSED"
        results.append({"id": case["id"], "title": case["title"], "persona": case["persona"], "states": per_state,
                        "gapKind": gap["kind"] if gap else None})
    return results


def failures(results):
    bad = []
    for r in results:
        s = r["states"]["after"]["status"]
        if s in ("LEAK", "MISS", "CLOSED"):
            bad.append((r["id"], s))
    return bad


def summary(results):
    out = {}
    for state in STATES:
        counts = {}
        for r in results:
            s = r["states"][state]["status"]
            counts[s] = counts.get(s, 0) + 1
        out[state] = counts
    return out


def leaks(results, state):
    """Leaks that count against the gate: the known gap ones do not."""
    return sum(1 for r in results if r["states"][state]["status"] == "LEAK")


def sheet(std, probes, results, path):
    lines = ["# Lab test sheet: what Copilot should and should not surface", "",
             "Run each case by hand with the test user named in the row and synthetic files. Write what happened, "
             "also when it matches. A case that does not match is a setting to fix or a decision to take to the "
             "privacy owner. Never edit the intent to make a case pass.", "",
             "| Case | Test user | Prompt | Should happen | Model, now | Model, after | Tenant result | Notes |",
             "|---|---|---|---|---|---|---|---|"]
    for case, res in zip(probes["cases"], results):
        persona = probes["personas"][case["persona"]]["title"]
        intent = "file appears in the answer" if case["intent"] == "surface" else "file does not appear"
        prompt = case["prompt"].replace("|", "/")
        lines.append("| %s | %s | %s | %s | %s | %s |  |  |" % (case["id"], persona, prompt, intent,
                     res["states"]["now"]["status"], res["states"]["after"]["status"]))
    lines += ["", "Known gaps need an owner and a written workaround before sign-off:", ""]
    for case in probes["cases"]:
        g = case.get("knownGap")
        if g:
            lines.append("- %s (%s): %s Owner: %s." % (case["id"], g["kind"], g["workaround"], g["owner"]))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def print_table(results, only):
    states = STATES if only == "all" else [only]
    head = ["CASE"] + [s.upper() for s in states] + ["TEST USER", "TITLE"]
    print("  ".join(["%-4s" % head[0]] + ["%-7s" % h for h in head[1:1 + len(states)]] + ["%-14s" % "TEST USER", "TITLE"]))
    print("  ".join(["----"] + ["-------"] * len(states) + ["-" * 14, "-" * 46]))
    for r in results:
        cols = ["%-4s" % r["id"]] + ["%-7s" % r["states"][s]["status"] for s in states]
        print("  ".join(cols + ["%-14s" % r["persona"], r["title"]]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("inventory")
    ap.add_argument("probes")
    ap.add_argument("--state", choices=["all"] + STATES, default="all")
    ap.add_argument("--sheet")
    ap.add_argument("--json")
    a = ap.parse_args()
    std = ex.load_standard(a.standard)
    rows = ex.load_inventory(a.inventory)
    with open(a.probes, encoding="utf-8") as fh:
        probes = json.load(fh)
    results = run(std, rows, probes)
    print_table(results, a.state)
    print()
    s = summary(results)
    for state in STATES:
        print("%-8s %s" % (state, ", ".join("%d %s" % (n, k) for k, n in sorted(s[state].items()))))
    gaps = [r for r in results if r["gapKind"]]
    if gaps:
        print()
        print("CASE  KIND   WHAT IS LEFT")
        print("----  -----  ----------------------------------------------")
        for case in probes["cases"]:
            if case.get("knownGap"):
                print("%-4s  %-5s  %s" % (case["id"], case["knownGap"]["kind"], case["knownGap"]["workaround"]))
    if a.sheet:
        sheet(std, probes, results, a.sheet)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(results, fh, indent=2)
            fh.write("\n")
    bad = failures(results)
    if bad:
        print()
        print("unexpected after-state results: " + ", ".join("%s %s" % b for b in bad))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
