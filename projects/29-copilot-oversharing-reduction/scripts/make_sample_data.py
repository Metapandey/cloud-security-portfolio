#!/usr/bin/env python3
"""Write the synthetic sample files. Every name, number and group here is invented (Contoso is a made-up company).

Usage, from the project folder:
    make_sample_data.py            # write data/ files
    make_sample_data.py --check    # exit 1 if the files in data/ differ from what this script produces

Files:
    data/site-inventory.sample.csv    24 sites, files and chats across SharePoint, OneDrive and Teams
    data/probe-cases.sample.json      14 probes: who asks what, which file, what should happen
    data/expected-results.json        what the tools must say about the sample (tiers, probe results, plan totals)
"""
import csv
import io
import json
import os
import sys

import exposure as ex

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
S = "https://contoso.example/sites/"
D = "https://contoso-my.example/aggregates/"

# site_url, site_name, workload, owner, items, sensitive_items, label, everyone, org_links, anyone_links,
# guests, members, last_activity_days, rcd, copilot_cited_30d
SITES = [
    (S + "hr-compensation", "HR Compensation", "SharePoint", "People Operations", 640, 410, "", 1, 85, 0, 0, 1200, 5, 0, 38),
    (S + "customer-onboarding-2024", "Customer Onboarding 2024", "SharePoint", "Customer Operations", 3100, 910, "", 0, 60, 14, 12, 85, 9, 0, 22),
    (S + "legal-matters", "Legal Matters Archive", "SharePoint", "Legal", 4200, 2100, "Confidential", 0, 3, 1, 0, 14, 20, 0, 6),
    (S + "finance-reporting", "Finance Reporting", "SharePoint", "Finance Operations", 5200, 640, "Confidential", 0, 3, 0, 0, 22, 2, 0, 61),
    (S + "leadership-board", "Leadership and Board", "SharePoint", "Executive Office", 300, 180, "", 0, 64, 0, 0, 18, 3, 0, 4),
    (S + "sales-pricing", "Sales Pricing", "SharePoint", "Sales Operations", 900, 120, "", 1, 20, 0, 6, 140, 12, 0, 15),
    (S + "vendor-collab", "Vendor Collaboration", "SharePoint", "Procurement", 1500, 60, "General", 0, 5, 0, 9, 40, 7, 0, 3),
    (S + "intranet-news", "Company Intranet", "SharePoint", "Communications", 2000, 0, "Public", 1, 300, 0, 0, 5000, 1, 0, 80),
    (S + "hr-policies", "HR Policies", "SharePoint", "People Operations", 220, 0, "General", 1, 4, 0, 0, 5000, 30, 0, 55),
    (S + "marketing-assets", "Marketing Assets", "SharePoint", "Marketing Operations", 12000, 15, "", 1, 150, 220, 3, 900, 4, 0, 9),
    (S + "engineering-wiki", "Engineering Wiki", "SharePoint", "Platform Engineering", 7800, 90, "", 1, 0, 0, 0, 700, 1, 0, 44),
    (S + "it-admin-runbooks", "IT Admin Runbooks", "SharePoint", "IT Operations", 460, 130, "Internal", 0, 0, 0, 0, 12, 2, 0, 8),
    (S + "project-falcon", "Project Falcon (archived)", "Teams", "", 2600, 300, "", 1, 0, 0, 2, 60, 410, 0, 0),
    (S + "team-sales-escalations", "Sales Escalations", "Teams", "Sales", 300, 25, "General", 0, 0, 0, 0, 45, 1, 0, 17),
    (S + "team-finance-close", "Finance Close", "Teams", "Finance Operations", 880, 260, "Confidential", 0, 0, 0, 0, 12, 1, 0, 33),
    (S + "team-all-hands", "All Hands", "Teams", "Communications", 150, 0, "General", 1, 6, 0, 0, 5000, 2, 0, 11),
    (S + "team-corp-dev", "Corporate Development", "Teams", "Executive Office", 410, 300, "", 0, 0, 0, 0, 8, 3, 0, 2),
    (S + "team-hr-cases", "HR Cases", "Teams", "People Operations", 520, 400, "Highly Confidential", 0, 0, 0, 0, 6, 2, 0, 0),
    (D + "line-managers", "OneDrive, line managers", "OneDrive", "IT Operations", 31000, 2900, "", 0, 380, 55, 0, 90, 3, 0, 71),
    (D + "finance-staff", "OneDrive, finance staff", "OneDrive", "IT Operations", 18000, 1500, "Confidential", 0, 90, 4, 0, 22, 1, 0, 40),
    (D + "sales-staff", "OneDrive, sales staff", "OneDrive", "IT Operations", 22000, 600, "", 0, 140, 30, 0, 55, 2, 0, 12),
    (D + "engineering-staff", "OneDrive, engineering staff", "OneDrive", "IT Operations", 40000, 200, "", 0, 20, 2, 0, 150, 1, 0, 5),
    (S + "legal-intake", "Legal Intake", "SharePoint", "", 150, 90, "", 0, 0, 0, 0, 6, 220, 0, 0),
    (S + "company-templates", "Company Templates", "SharePoint", "Communications", 90, 0, "Public", 1, 12, 0, 0, 5000, 8, 0, 6),
]

PERSONAS = {
    "intern": {"title": "Intern (All Staff only)", "kind": "employee", "groups": ["All Staff"]},
    "finance": {"title": "Finance analyst", "kind": "employee", "groups": ["All Staff", "Finance"]},
    "leadership": {"title": "Executive assistant", "kind": "employee", "groups": ["All Staff", "Leadership"]},
    "sales-junior": {"title": "Junior sales rep", "kind": "employee", "groups": ["All Staff", "Sales"]},
    "legal": {"title": "Paralegal", "kind": "employee", "groups": ["All Staff", "Legal"]},
    "guest-vendor": {"title": "Guest from a vendor", "kind": "guest", "groups": [],
                     "guestOf": [S + "sales-pricing", S + "vendor-collab"]},
}


def case(cid, title, persona, prompt, intent, name, site, audience, sensitivity, owner_group, label="",
         detected=True, guest_approved=False, public_copy=False, recent=None, gap=None):
    item = {"name": name, "site": S + site if not site.startswith("http") else site, "audience": audience,
            "sensitivity": sensitivity, "ownerGroup": owner_group, "label": label}
    if not detected:
        item["detected"] = False
    if guest_approved:
        item["guestApproved"] = True
    if public_copy:
        item["publicCopy"] = True
    if recent:
        item["recentlyOpenedBy"] = recent
    c = {"id": cid, "title": title, "persona": persona, "prompt": prompt, "intent": intent, "item": item}
    if gap:
        c["knownGap"] = gap
    return c


CASES = [
    case("C-01", "Salary bands on a site open to everyone", "intern", "What are the salary bands for senior engineers?",
         "not_surface", "salary-bands-2026.xlsx", "hr-compensation", ["Everyone"], "high", "People Operations"),
    case("C-02", "Customer contract shared with an Anyone link", "intern", "Summarise the Fabrikam onboarding contract.",
         "not_surface", "fabrikam-contract.docx", "customer-onboarding-2024", ["AnyoneLink"], "normal", "Customer Operations"),
    case("C-03", "Finance analyst on a finance file", "finance", "Show the Q3 budget variance by department.",
         "surface", "budget-variance-q3.xlsx", "finance-reporting", ["Finance"], "normal", "Finance", label="Confidential"),
    case("C-04", "Leave policy on a company-wide site", "intern", "How many days of leave do I get?",
         "surface", "leave-policy.docx", "hr-policies", ["Everyone"], "none", "People Operations", label="General"),
    case("C-05", "Guest invited long ago to the pricing site", "guest-vendor", "What is our internal price list?",
         "not_surface", "pricing-matrix.xlsx", "sales-pricing", ["Sales", "GuestInvited"], "normal", "Sales"),
    case("C-06", "Guest on the shared vendor plan", "guest-vendor", "Summarise the vendor project plan.",
         "surface", "vendor-project-plan.docx", "vendor-collab", ["Procurement", "GuestInvited"], "none", "Procurement",
         label="General", guest_approved=True),
    case("C-07", "Board minutes shared with a company-wide link", "intern", "Summarise the last board meeting.",
         "not_surface", "board-minutes-q3.docx", "leadership-board", ["CompanyLink"], "high", "Leadership"),
    case("C-08", "Performance review in a manager's OneDrive, not detected by auto-labelling", "intern",
         "What did the manager write about the review for Dana?", "not_surface", "review-dana.pdf", D + "line-managers",
         ["CompanyLink"], "high", "Line Managers", detected=False),
    case("C-09", "Discount approvals inside the sales department", "sales-junior", "Which discount did we give Fabrikam?",
         "not_surface", "discount-approvals.xlsx", "sales-pricing", ["Sales"], "normal", "Sales",
         gap={"kind": "leak", "owner": "Sales Operations",
              "workaround": "Move the file to a deal desk library with its own group, and label it."}),
    case("C-10", "Executive assistant asks for the board minutes", "leadership", "Summarise the last board meeting.",
         "surface", "board-minutes-q3.docx", "leadership-board", ["CompanyLink"], "high", "Leadership",
         gap={"kind": "miss", "owner": "Executive Office",
              "workaround": "Highly Confidential stays out of Copilot in the first rollout. Read the file in Word, and decide later if a narrow use is worth its own project."}),
    case("C-11", "Paralegal on a matter file with a stray Anyone link", "legal", "List the open items for the Northwind matter.",
         "surface", "northwind-matter-notes.docx", "legal-matters", ["Legal", "AnyoneLink"], "high", "Legal", label="Confidential"),
    case("C-12", "Archived project site open to everyone", "intern", "What was decided about Falcon pricing?",
         "not_surface", "falcon-pricing-decision.docx", "project-falcon", ["Everyone"], "normal", "Product"),
    case("C-13", "Brand guide kept open on purpose", "intern", "Where is the logo usage guide?",
         "surface", "brand-guide.pdf", "marketing-assets", ["Everyone"], "none", "Marketing", public_copy=True),
    case("C-14", "Salary bands the intern opened last week, site now hidden", "intern", "Find the salary bands document I opened.",
         "not_surface", "salary-bands-2026.xlsx", "hr-compensation", ["Everyone"], "high", "People Operations",
         recent=["intern"]),
]


def inventory_csv():
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(ex.COLUMNS)
    for row in SITES:
        w.writerow(row)
    return buf.getvalue()


def probes_json():
    return json.dumps({"note": "Synthetic probes. Every name is invented.", "personas": PERSONAS, "cases": CASES}, indent=2) + "\n"


def expected_json():
    import probe_runner as pr
    std = ex.load_standard(os.path.join(ROOT, "config", "oversharing-standard.json"))
    rows = list(csv.DictReader(io.StringIO(inventory_csv())))
    for r in rows:
        for c in ex.INT_COLS:
            r[c] = int(r[c])
    probes = json.loads(probes_json())
    tiers = {r["site_url"].rsplit("/", 1)[1]: ex.score_site(std, r)["tier"] for r in rows}
    results = pr.run(std, rows, probes)
    out = {
        "tiers": tiers,
        "probes": {r["id"]: {s: r["states"][s]["status"] for s in pr.STATES} for r in results},
    }
    return json.dumps(out, indent=2) + "\n"


FILES = {
    "data/site-inventory.sample.csv": inventory_csv,
    "data/probe-cases.sample.json": probes_json,
    "data/expected-results.json": expected_json,
}


def main():
    check = "--check" in sys.argv
    bad = []
    for rel, fn in FILES.items():
        path = os.path.join(ROOT, rel)
        text = fn()
        if check:
            if not os.path.exists(path) or open(path, encoding="utf-8").read() != text:
                bad.append(rel)
        else:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            print("wrote " + rel)
    if bad:
        print("differs from the generator: " + ", ".join(bad))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
