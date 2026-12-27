#!/usr/bin/env python3
"""Shared scoring code for the Copilot oversharing kit. Other scripts import this file.

What it does:
    load_standard, load_inventory   read the standard and the site inventory
    score_site                      score one site from 0 to 100 and name the tier
    applicable_actions              every cleanup action a site needs, in the order to do them
    apply_fix                       return the site as it would look after the permanent fixes

How a site is scored (all numbers come from config/oversharing-standard.json):
    audience points  who can reach the site: Everyone except external users, Anyone links, company-wide
                     links, guests, a very large member list. Capped.
    sensitivity      a multiplier from 0.3 to 1.0. It grows with the share of sensitive items, and a
                     site with sensitive items and no label gets a bonus. An open site with nothing
                     sensitive in it still scores a little, because that can change.
    hygiene          no owner, and no activity for the stale period, added after the multiplier
    Copilot use      a factor of 1.1 or 1.2 when Copilot has cited the site in the last 30 days
    RCD              half the score when Restricted Content Discovery already hides the site (SharePoint and
                     Teams sites only, because Microsoft does not support it on OneDrive)
    open labels      a site labelled Public is open on purpose, so its audience points are not counted
Standard library only.
"""
import csv
import json

TIERS = ["Critical", "High", "Medium", "Low"]
INT_COLS = ["items", "sensitive_items", "everyone_except_external", "org_wide_links", "anyone_links", "guests",
            "members", "last_activity_days", "rcd", "copilot_cited_30d"]
COLUMNS = ["site_url", "site_name", "workload", "owner", "items", "sensitive_items", "label",
           "everyone_except_external", "org_wide_links", "anyone_links", "guests", "members",
           "last_activity_days", "rcd", "copilot_cited_30d"]


def load_standard(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_inventory(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = [c for c in COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError("inventory is missing columns: " + ", ".join(missing))
        for n, raw in enumerate(reader, start=2):
            row = dict(raw)
            for col in INT_COLS:
                try:
                    row[col] = int(row[col])
                except (TypeError, ValueError):
                    raise ValueError("line %d, column %s is empty or not a whole number. Fill it from the data access "
                                     "governance reports or query Q-01." % (n, col))
            rows.append(row)
    return rows


def audience_points(std, r):
    a = std["exposure"]["audience"]
    pts = 0
    if r["everyone_except_external"]:
        pts += a["everyoneExceptExternal"]
    if r["anyone_links"] > 0:
        pts += a["anyoneLinks"]
    if r["org_wide_links"] > 0:
        pts += a["orgWideLinksAny"]
    if r["org_wide_links"] >= a["orgWideLinksManyThreshold"]:
        pts += a["orgWideLinksMany"]
    if r["guests"] >= a["guestsAnyThreshold"]:
        pts += a["guestsAny"]
    if r["guests"] >= a["guestsManyThreshold"]:
        pts += a["guestsMany"]
    if r["members"] >= a["largeAudienceThreshold"]:
        pts += a["largeAudience"]
    return min(pts, a["audienceCap"])


def sensitivity_multiplier(std, r):
    s = std["exposure"]["sensitivity"]
    if r["items"] <= 0 or r["sensitive_items"] <= 0:
        return s["floor"]
    share = r["sensitive_items"] / r["items"]
    m = s["floor"] + (1 - s["floor"]) * min(1.0, share / s["shareForFull"])
    if not r["label"]:
        m += s["noLabelBonus"]
    return min(1.0, m)


def score_site(std, r):
    e = std["exposure"]
    open_on_purpose = r["label"] in e["openLabels"]
    aud = 0 if open_on_purpose else audience_points(std, r)
    mult = sensitivity_multiplier(std, r)
    hyg = 0
    if not r["owner"].strip():
        hyg += e["hygiene"]["noOwner"]
    if r["last_activity_days"] >= e["hygiene"]["staleDays"]:
        hyg += e["hygiene"]["stale"]
    use = 1.0
    if r["copilot_cited_30d"] > 0:
        use = e["copilotUse"]["anyFactor"]
    if r["copilot_cited_30d"] >= e["copilotUse"]["manyThreshold"]:
        use = e["copilotUse"]["manyFactor"]
    score = (aud * mult + hyg) * use
    if r["rcd"]:
        score *= e["rcdFactor"]
    score = round(min(score, e["cap"]), 1)
    return {"score": score, "tier": tier_for(std, score), "audience": aud, "multiplier": round(mult, 2),
            "hygiene": hyg, "use": use}


def tier_for(std, score):
    t = std["exposure"]["tiers"]
    for name in ["Critical", "High", "Medium"]:
        if score >= t[name]:
            return name
    return "Low"


def applicable_actions(std, r):
    """Every action the site needs, most exposure removed first."""
    e = std["exposure"]
    sens = r["sensitive_items"] > 0
    open_on_purpose = r["label"] in e["openLabels"]
    ids = []
    if not open_on_purpose:
        if r["anyone_links"] > 0 and sens:
            ids.append("A1")
        if r["everyone_except_external"] and sens:
            ids.append("A2")
        if r["org_wide_links"] > 0 and (sens or r["org_wide_links"] >= e["audience"]["orgWideLinksManyThreshold"]):
            ids.append("A3")
        if r["guests"] >= e["audience"]["guestsAnyThreshold"]:
            ids.append("A5")
    if sens and not r["label"]:
        ids.append("A4")
    if not r["owner"].strip():
        ids.append("A6")
    if r["last_activity_days"] >= e["hygiene"]["staleDays"]:
        ids.append("A7")
    return ids or ["A8"]


def action_by_id(std, action_id):
    for a in std["actions"]:
        if a["id"] == action_id:
            return a
    raise KeyError(action_id)


def apply_fix(std, r):
    """The site after the permanent fixes. Staleness and the size of the member list stay as they are."""
    f = dict(r)
    ids = applicable_actions(std, r)
    if "A1" in ids:
        f["anyone_links"] = 0
    if "A2" in ids:
        f["everyone_except_external"] = 0
    if "A3" in ids:
        f["org_wide_links"] = 0
    if "A5" in ids:
        f["guests"] = min(f["guests"], std["fix"]["approvedGuestsKept"])
    if "A4" in ids:
        f["label"] = std["labels"]["forNormalSensitivity"]
    if "A6" in ids:
        f["owner"] = "Named owner (assigned)"
    if "A1" in ids or "A2" in ids or "A3" in ids:
        # A site that was open to the company becomes a site for its own members.
        f["members"] = min(f["members"], std["exposure"]["audience"]["largeAudienceThreshold"] - 1)
    return f


def fixed_inventory(std, rows):
    """Apply every fix to the tiers named in the standard, and only the always actions to the rest."""
    out = []
    for r in rows:
        if score_site(std, r)["tier"] in std["fix"]["tiers"]:
            out.append(apply_fix(std, r))
        else:
            n = dict(r)
            if "A1" in std["fix"]["alwaysActions"] and "A1" in applicable_actions(std, r):
                n["anyone_links"] = 0
            out.append(n)
    return out


def interim_inventory(std, rows):
    """Hide the tiers named in the standard. Restricted Content Discovery only works on SharePoint sites,
    so OneDrive gets the fallback action (remove Anyone links) instead."""
    out = []
    for r in rows:
        n = dict(r)
        if score_site(std, r)["tier"] in std["interim"]["tiers"]:
            if r["workload"] in std["interim"]["workloads"]:
                n["rcd"] = 1
            elif std["interim"]["fallbackAction"] == "A1":
                n["anyone_links"] = 0
        out.append(n)
    return out
