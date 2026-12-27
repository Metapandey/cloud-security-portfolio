#!/usr/bin/env python3
"""Regenerate the synthetic sample data for project 28.

Usage, from the project folder:
    make_sample_data.py     # writes data/dlp-export.sample.json, data/exception-register.sample.csv
                            # and data/sharing-inventory.sample.csv

ideal_export(std) builds the export a tenant would have if it matched the standard exactly. The validator
uses it to prove the standard passes its own controls. sample_export(std) starts from that and breaks
things on purpose, so every kind of result (PASS, FAIL, EXCEPTION, NOT CHECKED) shows up. The tenant is
the made-up contoso.example with an all-zero tenant ID. The expected statuses are kept in
data/expected-results.json and are written by hand, not by this script. Standard library only.
"""
import copy
import csv
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TENANT = {"name": "Contoso (synthetic)", "id": "00000000-0000-0000-0000-000000000000",
          "collected": "2026-12-14T09:00:00Z"}
SIT_NAME_KEY = "sit"


def ideal_export(std):
    sit_name = {s["id"]: s["name"] for s in std["sensitiveInfoTypes"]}
    policies = []
    for p in std["dlpPolicies"]:
        rules = []
        for r in p["rules"]:
            rule = {k: v for k, v in r.items() if k not in ("id", "sit")}
            if "sit" in r:
                rule["sit"] = sit_name[r["sit"]]
            rules.append(rule)
        policies.append({"name": p["name"], "mode": p["mode"], "modeSince": "2026-11-02", "locations": list(p["locations"]),
                         "scope": {"type": "All"}, "helpUrl": p["helpUrl"], "rules": rules})
    ret = std["retention"]
    return {
        "tenant": dict(TENANT),
        "tenantSettings": {
            "auditLogIngestion": True, "dlpAlertsToWorkspace": True,
            "sharePointSharingCapability": "ExternalUserSharingOnly", "anyoneLinkExpireDays": 0,
            "defaultSharingLinkType": "Direct", "showEveryoneExceptExternalUsersClaim": False,
            "externalUserExpirationRequired": True, "externalUserExpireInDays": 90,
            "sharingDomainRestrictionMode": "AllowList"},
        "dlpPolicies": policies,
        "retentionPolicies": [{"name": p["name"], "locations": list(p["locations"]), "durationDays": p["durationDays"],
                               "enabled": True, "action": p["action"]} for p in ret["policies"]],
        "retentionLabels": [{"name": l["name"], "durationDays": l["durationDays"], "action": l["action"],
                             "record": l["record"], "dispositionReview": l["dispositionReview"],
                             "published": l["published"]} for l in ret["labels"]],
        "cases": [{"name": "Case 2026 supplier dispute", "status": "Active", "createdOn": "2026-09-01", "lastReviewed": "2026-11-20"}],
        "roleGroups": [{"name": "Content Explorer Content Viewer", "members": 3},
                       {"name": "eDiscovery Manager", "members": 4}],
    }


def sample_export(std):
    e = ideal_export(std)
    pol = {p["name"]: p for p in e["dlpPolicies"]}
    pii = pol["Contoso-DLP-Customer-PII"]
    pii["locations"] = ["Exchange", "SharePoint"]
    pii["scope"] = {"type": "Group", "groups": ["SG-Contact-Centre"]}
    pii["rules"][0]["minConfidence"] = 65
    patient = pol["Contoso-DLP-Patient-Information"]
    patient["mode"] = "TestWithNotifications"
    patient["modeSince"] = "2026-09-15"
    pol["Contoso-DLP-Labelled-Content"]["helpUrl"] = ""
    ret = {p["name"]: p for p in e["retentionPolicies"]}
    ret["Contoso-Retention-Teams-Messages"]["locations"] = ["TeamsChat"]
    lab = {l["name"]: l for l in e["retentionLabels"]}
    lab["Finance-Record"]["dispositionReview"] = False
    lab["Patient-Record"]["published"] = False
    ts = e["tenantSettings"]
    ts["sharePointSharingCapability"] = "ExternalUserAndGuestSharing"
    ts["defaultSharingLinkType"] = "Internal"
    ts["externalUserExpireInDays"] = 180
    del ts["dlpAlertsToWorkspace"]
    e["cases"].append({"name": "Case 2025 HR inquiry", "status": "Active", "createdOn": "2025-08-12", "lastReviewed": None})
    e["roleGroups"][1]["members"] = 9
    return e


REGISTER = [
    ["exception_id", "control_id", "scope", "reason", "compensating_control", "owner", "approved_by", "approved_on", "expires_on", "ticket"],
    ["EX-001", "DLP-08", "Customer PII policy for the contact centre group",
     "Scripts used by the contact centre send account numbers to a partner and need rework before the policy covers everyone",
     "The group is covered, the audit log is searched weekly for matches outside it and the rework is planned",
     "Contact Centre Operations", "Head of IT (example)", "2026-10-01", "2027-03-30", "CHG-3110"],
    ["EX-002", "SHR-02", "Campaign sites in the marketing area",
     "Campaign pages link to files with company-wide links until the asset library moves",
     "Only the marketing area is affected and the sites hold no labelled files",
     "Marketing Operations", "Head of IT (example)", "2026-04-05", "2026-09-30", "CHG-2987"],
    ["EX-003", "RET-06", "Chat export retention",
     "A short deletion window was asked for the chat export library",
     "The window was set to 365 days",
     "Compliance Operations", "Head of IT (example)", "2026-09-01", "2027-02-01", "CHG-3042"],
    ["EX-004", "SHR-04", "Supplier guests",
     "Supplier guests need access for a long project",
     "Reviewed by the project lead",
     "", "Head of IT (example)", "2026-11-01", "2027-02-01", "CHG-3150"],
]

INVENTORY_HEADER = ["site_url", "site_name", "primary_owner", "items", "sensitive_items", "label", "anyone_links",
                    "company_links", "everyone_group", "guests", "last_activity_days"]
U = "https://contoso.example/sites/"
INVENTORY = [
    [U + "finance-reporting", "Finance Reporting", "Finance Operations", 5200, 640, "Confidential-AllEmployees", 0, 3, 0, 0, 2],
    [U + "customer-onboarding-2024", "Customer Onboarding 2024", "Customer Operations", 3100, 910, "", 14, 40, 1, 12, 9],
    [U + "hr-case-files", "HR Case Files", "People Operations", 800, 400, "HighlyConfidential-AllEmployees", 0, 0, 0, 0, 3],
    [U + "marketing-assets", "Marketing Assets", "Marketing Operations", 12000, 15, "", 220, 150, 1, 3, 4],
    [U + "clinic-referrals", "Clinic Referrals", "Clinical Administration", 2400, 1100, "", 0, 9, 1, 0, 6],
    [U + "legacy-projects-2019", "Legacy Projects 2019", "", 4300, 40, "", 2, 12, 1, 0, 640],
    [U + "intranet-news", "Intranet News", "Communications", 900, 0, "Public", 5, 0, 1, 0, 1],
    [U + "vendor-collaboration", "Vendor Collaboration", "Procurement", 1800, 120, "General", 0, 2, 0, 28, 12],
    [U + "payroll-archive", "Payroll Archive", "Finance Operations", 650, 520, "Confidential-AllEmployees", 0, 0, 0, 0, 200],
    [U + "project-atlas", "Project Atlas", "Programme Office", 2100, 30, "General", 3, 4, 0, 5, 7],
    [U + "it-runbooks", "IT Runbooks", "IT Operations", 700, 0, "General", 0, 0, 0, 0, 11],
    [U + "board-papers", "Board Papers", "Company Secretary", 120, 60, "HighlyConfidential-NamedRecipients", 0, 0, 0, 2, 15],
    [U + "sales-proposals", "Sales Proposals", "Sales Operations", 3300, 480, "", 18, 60, 0, 9, 5],
    [U + "branch-forms", "Branch Forms", "Retail Operations", 1500, 20, "General", 0, 25, 1, 0, 30],
    [U + "audit-evidence", "Audit Evidence", "Internal Audit", 950, 110, "Confidential-AllEmployees", 0, 0, 0, 3, 14],
    [U + "old-merger-room", "Old Merger Room", "", 410, 190, "", 0, 0, 0, 14, 400],
    [U + "events-2025", "Events 2025", "Marketing Operations", 600, 5, "", 40, 10, 0, 0, 260],
    [U + "legal-contracts", "Legal Contracts", "Legal Operations", 3900, 1300, "Confidential-Partners", 1, 5, 0, 6, 8],
    [U + "training-materials", "Training Materials", "Learning and Development", 2200, 0, "General", 0, 8, 1, 0, 20],
    [U + "supplier-onboarding", "Supplier Onboarding", "Procurement", 780, 210, "General", 6, 12, 0, 11, 18],
]


def main():
    std = json.load(open(os.path.join(ROOT, "config", "dlp-standard.json"), encoding="utf-8"))
    out = os.path.join(ROOT, "data")
    with open(os.path.join(out, "dlp-export.sample.json"), "w", encoding="utf-8") as fh:
        json.dump(sample_export(std), fh, indent=2)
        fh.write("\n")
    with open(os.path.join(out, "exception-register.sample.csv"), "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(REGISTER)
    with open(os.path.join(out, "sharing-inventory.sample.csv"), "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows([INVENTORY_HEADER] + INVENTORY)
    print("wrote data/dlp-export.sample.json, data/exception-register.sample.csv and data/sharing-inventory.sample.csv")


if __name__ == "__main__":
    main()
