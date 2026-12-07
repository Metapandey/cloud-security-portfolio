#!/usr/bin/env python3
"""Render PIM role settings and access review definitions for Microsoft Entra roles.

Usage: render_pim_rules.py CATALOG PARAMS --out build [--role NAME] [--today 2026-12-01] [--lab]

For every Microsoft Entra role in the catalog it writes a folder with:
  role.json                                  role name and template ID
  <RuleId>.json                              one Graph body per policy rule, for PATCH
  review.json                                a recurring access review definition, for POST
Azure resource roles are listed but not rendered, because their settings use the Azure
Resource Manager roleManagementPolicies endpoint, which runbook 03 covers.

Production behaviour is the default. A tier that needs approval needs TIER0_APPROVER_GROUP, and the
script stops without it. With --lab the approval requirement is switched off for that tier instead, and
the build carries a LAB marker. If your params still hold the example IDs, the build carries an
EXAMPLE_IDS marker and deploy-pim-rules.sh refuses to apply it.
"""
import argparse
import json
import os
import re
import sys

from pimlib import catalog_roles, load_json, role_label, today_or

EXAMPLE_PREFIX = "00000000-0000-0000-0000-0000000000"
GUID = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")


def target(caller, level):
    return {"caller": caller, "operations": ["all"], "level": level, "inheritableSettings": [], "enforcedSettings": []}


def rules_for(cfg, params, lab, notes):
    approver = params.get("TIER0_APPROVER_GROUP", "")
    claim = params.get("TIER0_AUTH_CONTEXT_CLAIM", "")
    need_approval = cfg["require_approval"]
    if need_approval and not approver:
        if not lab:
            sys.exit("error: a tier that needs approval has no TIER0_APPROVER_GROUP in the params. Add the group or use --lab.")
        notes.add("LAB: approval switched off because no approver group was given")
        need_approval = False
    if need_approval and not GUID.match(approver):
        sys.exit("error: TIER0_APPROVER_GROUP is not a GUID")
    use_ctx = cfg["use_auth_context"] and bool(claim)
    if cfg["use_auth_context"] and not claim:
        notes.add("no authentication context claim given, MFA on activation is used instead")
    enabled = []
    if cfg["require_mfa"] and not use_ctx:
        enabled.append("MultiFactorAuthentication")
    if cfg["require_justification"]:
        enabled.append("Justification")
    if cfg["require_ticket"]:
        enabled.append("Ticketing")
    stage = {"approvalStageTimeOutInDays": 1, "isApproverJustificationRequired": True, "escalationTimeInMinutes": 0,
             "isEscalationEnabled": False,
             "primaryApprovers": [{"@odata.type": "#microsoft.graph.groupMembers", "groupId": approver}] if need_approval else []}
    rules = {
        "Expiration_EndUser_Assignment": {
            "@odata.type": "#microsoft.graph.unifiedRoleManagementPolicyExpirationRule", "id": "Expiration_EndUser_Assignment",
            "isExpirationRequired": True, "maximumDuration": f"PT{cfg['max_activation_hours']}H", "target": target("EndUser", "Assignment")},
        "Enablement_EndUser_Assignment": {
            "@odata.type": "#microsoft.graph.unifiedRoleManagementPolicyEnablementRule", "id": "Enablement_EndUser_Assignment",
            "enabledRules": enabled, "target": target("EndUser", "Assignment")},
        "Approval_EndUser_Assignment": {
            "@odata.type": "#microsoft.graph.unifiedRoleManagementPolicyApprovalRule", "id": "Approval_EndUser_Assignment",
            "target": target("EndUser", "Assignment"),
            "setting": {"isApprovalRequired": need_approval, "isApprovalRequiredForExtension": False,
                        "isRequestorJustificationRequired": True, "approvalMode": "SingleStage", "approvalStages": [stage]}},
        "Expiration_Admin_Eligibility": {
            "@odata.type": "#microsoft.graph.unifiedRoleManagementPolicyExpirationRule", "id": "Expiration_Admin_Eligibility",
            "isExpirationRequired": True, "maximumDuration": f"P{cfg['max_eligibility_days']}D", "target": target("Admin", "Eligibility")},
        "Expiration_Admin_Assignment": {
            "@odata.type": "#microsoft.graph.unifiedRoleManagementPolicyExpirationRule", "id": "Expiration_Admin_Assignment",
            "isExpirationRequired": not cfg["allow_permanent_active"],
            "maximumDuration": f"P{params['_max_active_days']}D" if not cfg["allow_permanent_active"] else "P365D",
            "target": target("Admin", "Assignment")},
        "Notification_Admin_EndUser_Assignment": {
            "@odata.type": "#microsoft.graph.unifiedRoleManagementPolicyNotificationRule", "id": "Notification_Admin_EndUser_Assignment",
            "notificationType": "Email", "recipientType": "Admin", "notificationLevel": "All" if cfg["notify_admins_on_activation"] else "Critical",
            "isDefaultRecipientsEnabled": True, "notificationRecipients": list(params.get("NOTIFY_RECIPIENTS", [])),
            "target": target("EndUser", "Assignment")},
    }
    if use_ctx:
        rules["AuthenticationContext_EndUser_Assignment"] = {
            "@odata.type": "#microsoft.graph.unifiedRoleManagementPolicyAuthenticationContextRule",
            "id": "AuthenticationContext_EndUser_Assignment", "isEnabled": True, "claimValue": claim,
            "target": target("EndUser", "Assignment")}
    return rules


def review_for(cfg, role, params, start):
    reviewer = params.get("REVIEWER_GROUP", "")
    fallback = params.get("FALLBACK_REVIEWER_GROUP", "")
    months = max(1, round(cfg["review_frequency_days"] / 30))
    body = {
        "displayName": f"Access review: {role['name']} (every {cfg['review_frequency_days']} days)",
        "descriptionForAdmins": f"Review eligible and active assignments to {role['name']}",
        "descriptionForReviewers": f"Keep only people who still need {role['name']}. Say why when you approve.",
        "scope": {"@odata.type": "#microsoft.graph.accessReviewQueryScope",
                  "query": f"/roleManagement/directory/roleDefinitions/{role['id']}", "queryType": "MicrosoftGraph"},
        "reviewers": [{"query": f"/groups/{reviewer}/transitiveMembers", "queryType": "MicrosoftGraph"}],
        "fallbackReviewers": [{"query": f"/groups/{fallback}/transitiveMembers", "queryType": "MicrosoftGraph"}] if fallback else [],
        "settings": {"mailNotificationsEnabled": True, "reminderNotificationsEnabled": True, "justificationRequiredOnApproval": True,
                     "defaultDecisionEnabled": False, "defaultDecision": "None", "instanceDurationInDays": 7,
                     "autoApplyDecisionsEnabled": True, "recommendationsEnabled": True,
                     "recurrence": {"pattern": {"type": "absoluteMonthly", "interval": months},
                                    "range": {"type": "noEnd", "startDate": start}}},
    }
    return body


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("catalog")
    ap.add_argument("params")
    ap.add_argument("--out", required=True)
    ap.add_argument("--role")
    ap.add_argument("--today")
    ap.add_argument("--lab", action="store_true")
    args = ap.parse_args()
    catalog, params = load_json(args.catalog), load_json(args.params)
    params["_max_active_days"] = catalog.get("max_active_assignment_days", 30)
    start = today_or(args.today).isoformat()
    os.makedirs(args.out, exist_ok=True)
    notes, rendered, skipped = set(), 0, []
    for role in catalog_roles(catalog):
        if args.role and role["name"] != args.role:
            continue
        if role["plane"] != "entra":
            skipped.append(role_label({"plane": "azure", "role": role["name"], "scope": role["scope"]}))
            continue
        folder = os.path.join(args.out, slug(role["name"]))
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "role.json"), "w", encoding="utf-8") as fh:
            json.dump({"name": role["name"], "id": role["id"], "tier": role["tier"]}, fh, indent=2)
            fh.write("\n")
        rules = rules_for(role, params, args.lab, notes)
        for rule_id, body in rules.items():
            with open(os.path.join(folder, rule_id + ".json"), "w", encoding="utf-8") as fh:
                json.dump(body, fh, indent=2)
                fh.write("\n")
        if params.get("REVIEWER_GROUP"):
            with open(os.path.join(folder, "review.json"), "w", encoding="utf-8") as fh:
                json.dump(review_for(role, role, params, start), fh, indent=2)
                fh.write("\n")
        elif args.lab:
            notes.add("LAB: no REVIEWER_GROUP, access review definitions were not written")
        else:
            sys.exit("error: REVIEWER_GROUP is missing from the params. Add the group or use --lab.")
        rendered += 1
    text = json.dumps(params)
    for marker, present in (("LAB", args.lab and any(n.startswith("LAB") for n in notes)), ("EXAMPLE_IDS", EXAMPLE_PREFIX in text)):
        path = os.path.join(args.out, marker)
        if present:
            open(path, "w").write(marker + "\n")
        elif os.path.exists(path):
            os.remove(path)
    print(f"rendered {rendered} Entra role(s) into {args.out}, each with its policy rules and an access review definition")
    for n in sorted(notes):
        print("note:", n)
    if EXAMPLE_PREFIX in text:
        print("note: params still hold the example IDs, the build cannot be applied")
    if skipped:
        print("not rendered (Azure resource roles, see runbook 03): " + ", ".join(skipped))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
