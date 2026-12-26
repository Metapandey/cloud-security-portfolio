#!/usr/bin/env python3
"""Regenerate the synthetic tenant export, the exception register and the ring metrics.

Usage, from the project folder:
    make_sample_data.py            # write the files in data/

ideal_export() is the export of a tenant that follows the standard. The validator uses it to prove that the
standard passes its own controls. Everything here is invented. Standard library only.
"""
import copy
import csv
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def ideal_export(std):
    lab, dlp = std["label"], {r["id"]: r for r in std["copilotRules"]}
    return {
        "tenant": {"name": "Contoso Health (synthetic)", "id": "00000000-0000-0000-0000-000000000000",
                   "collected": "2026-12-14T09:00:00Z"},
        "agreements": {"baaConfirmed": True, "riskAnalysisAgeDays": 40},
        "infoTypes": {"created": [s["name"] for s in std["sensitiveInfoTypes"]]},
        "label": {"exists": True, "encryption": lab["encryption"], "staffRights": list(lab["staffRights"]),
                  "autoLabelMode": "Enable", "sharePointLabelsEnabled": True, "phiSitesDefaultLabelled": True},
        "copilotDlp": {k: {"mode": "Enable", "scope": "All", "confidence": r.get("minConfidence", 0)} for k, r in dlp.items()},
        "webSearch": {"phiUsers": "Disabled"},
        "conditionalAccess": {"copilotDeviceState": "enabled", "copilotDeviceGrant": ["compliantDevice"],
                              "breakGlassExcluded": True, "mfaState": "enabled"},
        "access": {"openPhiSites": 0, "licensedByGroup": True},
        "audit": {"unifiedAuditLog": True, "copilotRecordRetentionDays": 2555, "copilotToWorkspace": True},
        "retention": {"copilotLocationPolicy": True, "copilotInteractionDays": 2555},
        "people": {"trainedPercent": 100, "daysSinceLogReview": 7},
    }


def sample_export(std):
    e = copy.deepcopy(ideal_export(std))
    e["agreements"]["riskAnalysisAgeDays"] = 430
    e["infoTypes"]["created"].remove("Contoso encounter number")
    e["label"]["staffRights"].append("EXTRACT")
    e["label"]["autoLabelMode"] = "TestWithoutNotifications"
    e["copilotDlp"]["CR-2"]["mode"] = "TestWithNotifications"
    e["copilotDlp"]["CR-4"]["mode"] = "Missing"
    e["webSearch"]["phiUsers"] = "NotConfigured"
    e["conditionalAccess"]["copilotDeviceState"] = "enabledForReportingButNotEnforced"
    e["access"]["openPhiSites"] = 3
    e["audit"]["copilotRecordRetentionDays"] = 180
    del e["audit"]["copilotToWorkspace"]
    e["retention"]["copilotLocationPolicy"] = False
    e["people"]["trainedPercent"] = 82
    return e


EXCEPTIONS = [
    ["exception_id", "control_id", "scope", "reason", "compensating_control", "owner", "approved_by", "approved_on", "expires_on"],
    ["EX-001", "LBL-03", "Archive sites", "Auto-labeling simulation is still being read", "Sites have a default label", "Compliance Lead", "Privacy Officer", "2026-11-20", "2027-01-31"],
    ["EX-002", "DEV-01", "Visiting clinicians", "Compliant device rule waits for new laptops", "MFA on every sign-in", "Endpoint Lead", "Privacy Officer", "2026-08-15", "2026-10-31"],
    ["EX-003", "DLP-04", "All users", "External mail rule is in preview", "Mail filter scans for injection", "", "Privacy Officer", "2026-12-01", "2027-03-01"],
    ["EX-004", "AUD-01", "All users", "Audit was off during a migration", "None", "IT Lead", "Privacy Officer", "2026-12-01", "2027-02-01"],
]

RINGS = [
    ["ring", "name", "users", "days_in_ring", "lab_cases_failed", "phi_leaks", "open_high_findings", "prompt_blocks_reviewed_pct", "trained_pct", "support_tickets_open"],
    ["R0", "Lab and IT", "12", "21", "0", "0", "0", "100", "100", "0"],
    ["R1", "Back office, no PHI role", "60", "16", "0", "0", "0", "100", "98", "2"],
    ["R2", "Billing and scheduling", "140", "9", "0", "0", "2", "74", "91", "6"],
    ["R3", "Clinical staff", "380", "0", "0", "0", "2", "0", "61", "0"],
]


def write_csv(name, rows):
    with open(os.path.join(ROOT, "data", name), "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh, lineterminator="\n").writerows(rows)


def main():
    std = json.load(open(os.path.join(ROOT, "config", "copilot-hipaa-standard.json"), encoding="utf-8"))
    with open(os.path.join(ROOT, "data", "copilot-export.sample.json"), "w", encoding="utf-8") as fh:
        json.dump(sample_export(std), fh, indent=2)
        fh.write("\n")
    write_csv("exception-register.sample.csv", EXCEPTIONS)
    write_csv("ring-metrics.sample.csv", RINGS)
    print("wrote copilot-export.sample.json, exception-register.sample.csv, ring-metrics.sample.csv")


if __name__ == "__main__":
    main()
