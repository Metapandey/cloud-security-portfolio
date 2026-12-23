#!/usr/bin/env python3
"""Regenerate the synthetic sample data for project 27.

Usage, from the project folder:
    make_sample_data.py            # writes data/labels-export.sample.json and data/exception-register.sample.csv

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


def ideal_export(std):
    labels = []
    for l in std["taxonomy"]:
        labels.append({"name": l["name"], "displayName": l["displayName"], "parent": l["parent"],
                       "priority": l["priority"], "tooltip": l["tooltip"], "description": l["description"],
                       "contentTypes": list(l["contentTypes"]), "encryption": copy.deepcopy(l["encryption"]),
                       "marking": copy.deepcopy(l["marking"]), "container": copy.deepcopy(l["container"])})
    all_names = [l["name"] for l in std["taxonomy"]]
    policies = []
    for p in std["publishing"]["policies"]:
        policies.append({"name": p["name"], "scope": {"type": "Group", "groups": [p["group"]]},
                         "labels": all_names if p["labels"] == "all" else list(p["labels"]),
                         "defaultLabel": p["defaultLabel"], "mandatory": p["mandatory"],
                         "requireDowngradeJustification": p["requireDowngradeJustification"],
                         "emailInheritAttachmentLabel": p["emailInheritAttachmentLabel"], "helpUrl": p["helpUrl"]})
    sit_name = {s["id"]: s["name"] for s in std["sensitiveInfoTypes"]}
    auto = []
    for a in std["autoLabeling"]:
        auto.append({"name": a["name"], "label": a["label"], "mode": a["mode"], "modeSince": "2026-11-02",
                     "locations": list(a["locations"]),
                     "rules": [{"sit": sit_name[a["sit"]], "minCount": a["minCount"], "minConfidence": a["minConfidence"]}]})
    return {"tenant": dict(TENANT), "tenantSettings": {
                "officeFilesInSharePointOneDrive": True, "containerLabelsEnabled": True, "auditLogIngestion": True,
                "superUserFeature": True, "superUserRecoveryGroup": "SG-Label-Recovery", "labelActivityToWorkspace": True},
            "labels": labels, "policies": policies, "autoLabelPolicies": auto}


def sample_export(std):
    e = ideal_export(std)
    by = {l["name"]: l for l in e["labels"]}
    pol = {p["name"]: p for p in e["policies"]}
    # An old label that was never retired. It is in no policy.
    e["labels"].append({"name": "Internal-Use-Only-Legacy", "displayName": "Internal Use Only (old)", "parent": None,
                        "priority": 8, "tooltip": "Old label.", "description": "Replaced by General in 2025.",
                        "contentTypes": ["File", "Email"], "encryption": None,
                        "marking": {"header": None, "footer": None, "watermark": None}, "container": None})
    by["Confidential-Partners"]["tooltip"] = ""
    by["Confidential-AllEmployees"]["marking"]["footer"] = None
    by["Confidential-AllEmployees"]["container"]["unmanagedDeviceAccess"] = "Full"
    by["HighlyConfidential-AllEmployees"]["encryption"]["offlineDays"] = 90
    pol["Contoso-Labels-AllStaff"]["mandatory"] = False
    pol["Contoso-Labels-AllStaff"]["emailInheritAttachmentLabel"] = False
    pol["Contoso-Labels-Contractors"]["scope"] = {"type": "Users", "users": ["user1@contoso.example", "user2@contoso.example"]}
    pol["Contoso-Labels-Contractors"]["helpUrl"] = ""
    auto = {a["name"]: a for a in e["autoLabelPolicies"]}
    auto["AL-02 Customer account numbers"]["mode"] = "Simulation"
    auto["AL-02 Customer account numbers"]["modeSince"] = "2026-09-02"
    e["autoLabelPolicies"] = [a for a in e["autoLabelPolicies"] if not a["name"].startswith("AL-03")]
    contract = auto["AL-04 Contract numbers"]
    contract["rules"][0]["minConfidence"] = 65
    contract["locations"] = ["Exchange"]
    del e["tenantSettings"]["labelActivityToWorkspace"]
    return e


REGISTER = [
    ["exception_id", "control_id", "scope", "reason", "compensating_control", "owner", "approved_by", "approved_on", "expires_on", "ticket"],
    ["EX-001", "POL-03", "Finance team with macro workbooks",
     "The save prompt breaks scheduled macro workbooks until they are reworked",
     "The default label General is applied and a weekly unlabelled files report goes to the team lead",
     "Finance Systems", "Head of IT (example)", "2026-10-01", "2027-03-30", "CHG-2041"],
    ["EX-002", "PRO-02", "Sales laptops used on long trips",
     "Reps work offline for up to three months while visiting remote sites",
     "Laptops are encrypted and managed, and access is reviewed on return",
     "Sales Operations", "Head of IT (example)", "2026-04-05", "2026-09-30", "CHG-1977"],
    ["EX-003", "TAX-02", "Legal sublabels",
     "Legal asked for extra sublabels under Confidential",
     "Sublabels were kept to four",
     "Legal Operations", "Head of IT (example)", "2026-09-01", "2027-02-01", "CHG-2003"],
    ["EX-004", "CON-03", "Marketing project teams",
     "The teams share large video files with an agency from personal laptops",
     "Reviewed by the marketing manager",
     "", "Head of IT (example)", "2026-11-01", "2027-02-01", "CHG-2060"],
]


def main():
    std = json.load(open(os.path.join(ROOT, "config", "label-standard.json"), encoding="utf-8"))
    out = os.path.join(ROOT, "data")
    with open(os.path.join(out, "labels-export.sample.json"), "w", encoding="utf-8") as fh:
        json.dump(sample_export(std), fh, indent=2)
        fh.write("\n")
    with open(os.path.join(out, "exception-register.sample.csv"), "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(REGISTER)
    print("wrote data/labels-export.sample.json and data/exception-register.sample.csv")


if __name__ == "__main__":
    main()
