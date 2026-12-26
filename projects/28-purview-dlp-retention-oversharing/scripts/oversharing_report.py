#!/usr/bin/env python3
"""Rank sites by oversharing risk from a sharing inventory, and say what to do first.

Usage, from the project folder:
    oversharing_report.py STANDARD INVENTORY.csv [--top N] [--csv FILE] [--markdown FILE] [--json FILE]
                         [--fail-on Critical|High|Medium]

INVENTORY.csv has one row per site with these columns:
    site_url, site_name, primary_owner, items, sensitive_items, label, anyone_links, company_links,
    everyone_group, guests, last_activity_days
The sample in data/sharing-inventory.sample.csv is synthetic. On a real tenant, build the same columns
from SharePoint Advanced Management data access governance reports, the sharing links report, Content
Explorer counts and the site list. Nothing in this script reads a tenant.

Every weight, threshold and tier comes from the "oversharing" section of config/dlp-standard.json, so the
ranking is a decision written down in one place. A site scores points for each exposure:
    Anyone links on the site, with a bonus when the site also holds sensitive items
    the Everyone except external users group has access
    company-wide links
    guests, with more points when there are many
    the share of items that are sensitive, scaled to the full-points ratio
    no sensitivity label, no named owner, no activity for the stale period
The score is capped, then mapped to Critical, High, Medium or Low. Open sharing on a site whose label is in openLabels (Public) is not scored, because it is open on purpose.
The first action for a site is the one
that removes the most exposure. Standard library only. The exit code is 0 unless --fail-on is given and a
site at that tier or above exists.
"""
import argparse
import csv
import json
import sys

TIER_ORDER = ["Critical", "High", "Medium", "Low"]
INT_COLS = ["items", "sensitive_items", "anyone_links", "company_links", "everyone_group", "guests", "last_activity_days"]


def load_inventory(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for raw in csv.DictReader(fh):
            row = {k.strip(): (v or "").strip() for k, v in raw.items()}
            for c in INT_COLS:
                row[c] = int(row[c] or 0)
            rows.append(row)
    return rows


def plural(n, word):
    return f"{n} {word}" + ("" if n == 1 else "s")


def score_site(cfg, site):
    """Return (score, reasons, actions) for one site. Reasons are (points, text) pairs."""
    w = cfg["weights"]
    reasons, actions = [], []
    sensitive = site["sensitive_items"]
    ratio = sensitive / site["items"] if site["items"] else 0.0
    open_by_design = site["label"] in cfg["openLabels"]
    if site["anyone_links"] > 0 and not open_by_design:
        pts = w["anyoneLinks"] + (w["anyoneLinksWithSensitive"] if sensitive > 0 else 0)
        reasons.append((pts, plural(site["anyone_links"], "Anyone link") + (" on a site with sensitive items" if sensitive else "")))
        actions.append((pts, cfg["actions"]["anyoneLinks"]))
    if site["everyone_group"] > 0 and not open_by_design:
        reasons.append((w["everyoneGroup"], "open to Everyone except external users"))
        actions.append((w["everyoneGroup"], cfg["actions"]["everyoneGroup"]))
    if site["company_links"] > 0 and not open_by_design:
        reasons.append((w["companyLinks"], plural(site["company_links"], "company-wide link")))
        actions.append((w["companyLinks"], cfg["actions"]["companyLinks"]))
    if site["guests"] > 0:
        pts = w["guestsAny"] + (w["guestsMany"] if site["guests"] >= cfg["manyGuests"] else 0)
        reasons.append((pts, plural(site["guests"], "guest")))
        actions.append((pts, cfg["actions"]["guests"]))
    exposed = bool(reasons)
    if exposed and ratio >= cfg["sensitiveMinRatio"]:
        pts = round(w["sensitiveShareMax"] * min(1.0, ratio / cfg["sensitiveFullRatio"]))
        reasons.append((pts, f"{ratio:.0%} of items are sensitive"))
    if not site["label"] and sensitive > 0:
        reasons.append((w["unlabelled"], "no sensitivity label on a site with sensitive items"))
        actions.append((w["unlabelled"], cfg["actions"]["unlabelled"]))
    if not site["primary_owner"]:
        reasons.append((w["noOwner"], "no named owner"))
        actions.append((w["noOwner"], cfg["actions"]["noOwner"]))
    if site["last_activity_days"] >= cfg["staleDays"]:
        reasons.append((w["stale"], f"no activity for {site['last_activity_days']} days"))
        actions.append((w["stale"], cfg["actions"]["stale"]))
    total = min(cfg["cap"], sum(p for p, _ in reasons))
    return total, reasons, actions


def tier_of(cfg, total):
    return next(t["label"] for t in cfg["tiers"] if total >= t["min"])


def analyse(std, rows):
    cfg = std["oversharing"]
    out = []
    for site in rows:
        total, reasons, actions = score_site(cfg, site)
        actions.sort(key=lambda a: -a[0])
        why = [text for _, text in sorted(reasons, key=lambda r: -r[0])]
        out.append({**site, "score": total, "tier": tier_of(cfg, total), "whyList": why,
                    "why": "; ".join(why),
                    "firstAction": actions[0][1] if actions else "No action needed",
                    "allActions": [a for _, a in actions]})
    out.sort(key=lambda s: (-s["score"], s["site_name"]))
    return out


def table(rows, headers):
    widths = [max(len(str(x)) for x in col) for col in zip(headers, *rows)]
    line = lambda r: "  ".join(str(x).ljust(w) for x, w in zip(r, widths)).rstrip()
    return "\n".join([line(headers), line(["-" * w for w in widths])] + [line(r) for r in rows])


def summary(std, ranked):
    cfg = std["oversharing"]
    counts = {t["label"]: sum(1 for s in ranked if s["tier"] == t["label"]) for t in cfg["tiers"]}
    anyone = sum(s["anyone_links"] for s in ranked)
    anyone_sites = sum(1 for s in ranked if s["anyone_links"] > 0)
    sensitive_open = [s for s in ranked if s["sensitive_items"] > 0 and (s["anyone_links"] > 0 or s["everyone_group"] > 0)]
    stale = [s for s in ranked if s["last_activity_days"] >= cfg["staleDays"]]
    no_owner = [s for s in ranked if not s["primary_owner"]]
    return counts, [
        f"{len(ranked)} sites, " + ", ".join(f"{counts[t]} {t}" for t in TIER_ORDER),
        f"{anyone} Anyone links on {anyone_sites} sites",
        f"{len(sensitive_open)} sites hold sensitive items and are open to Anyone links or Everyone except external users",
        f"{len(stale)} sites have had no activity for {cfg['staleDays']} days or more, {len(no_owner)} have no owner",
    ]


def render_text(std, ranked, top):
    shown = ranked[:top] if top else ranked
    brief = lambda s: "; ".join(s["whyList"][:2]) + (f" (+{len(s['whyList']) - 2} more)" if len(s["whyList"]) > 2 else "")
    rows = [[s["score"], s["tier"], s["site_name"], s["primary_owner"] or "(none)", brief(s), s["firstAction"]] for s in shown]
    out = [table(rows, ["SCORE", "TIER", "SITE", "OWNER", "WHY", "FIRST ACTION"])]
    if top and len(ranked) > top:
        out.append(f"... {len(ranked) - top} more sites, lower scores")
    _, lines = summary(std, ranked)
    return "\n".join(out + [""] + lines)


def render_markdown(std, ranked):
    _, lines = summary(std, ranked)
    md = ["# Oversharing report", "", *[f"- {l}" for l in lines], "",
          "| Score | Tier | Site | Owner | Why | First action |", "|---|---|---|---|---|---|"]
    md += [f"| {s['score']} | {s['tier']} | {s['site_name']} | {s['primary_owner'] or '(none)'} | {s['why']} | {s['firstAction']} |" for s in ranked]
    return "\n".join(md) + "\n"


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("inventory")
    ap.add_argument("--top", type=int, default=0, help="show only the highest N sites on screen")
    ap.add_argument("--csv")
    ap.add_argument("--markdown")
    ap.add_argument("--json")
    ap.add_argument("--fail-on", choices=["Critical", "High", "Medium"])
    a = ap.parse_args(argv)
    std = json.load(open(a.standard, encoding="utf-8"))
    ranked = analyse(std, load_inventory(a.inventory))
    print(render_text(std, ranked, a.top))
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(["score", "tier", "site_url", "site_name", "primary_owner", "why", "first_action"])
            w.writerows([[s["score"], s["tier"], s["site_url"], s["site_name"], s["primary_owner"], s["why"], s["firstAction"]] for s in ranked])
    if a.markdown:
        open(a.markdown, "w", encoding="utf-8").write(render_markdown(std, ranked))
    if a.json:
        json.dump(ranked, open(a.json, "w"), indent=2)
    if a.fail_on:
        limit = TIER_ORDER.index(a.fail_on)
        if any(TIER_ORDER.index(s["tier"]) <= limit for s in ranked):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
