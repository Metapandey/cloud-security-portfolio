#!/usr/bin/env python3
"""Render Microsoft Graph request bodies for the lifecycle standard.

Usage:
  render_lifecycle.py STANDARD PARAMS --out DIR [--lab] [--schedule] [--today YYYY-MM-DD]

Writes, under DIR:
  catalog.json                      the entitlement management catalog
  packages/<id>/package.json        one access package per entry in the standard
  packages/<id>/resource.json       the group whose membership the package grants
  packages/<id>/policy.json         its assignment policy: who, approval, expiry, access review
  workflows/<name>.json             Lifecycle Workflows for joiner, mover and leaver steps
  incompatible.json                 pairs of packages nobody may hold together, in both directions
  manifest.json                     the order deploy-lifecycle.sh calls them in

Production behaviour is the default. A package that needs approval stops the render when its
approver group is missing, and so does a package with no entry in package_groups, because it would
grant nothing. --lab leaves the group out, switches approval off for those packages instead and writes a LAB
marker. Workflows are rendered with scheduling off (run on demand and test first). --schedule
renders them with scheduling on. If any group ID in PARAMS is an all-zero example, an EXAMPLE_IDS
marker is written and deploy-lifecycle.sh refuses to apply the build.
Standard library only. Calls nothing.
"""
import argparse
import json
import os
import sys

import lifelib as L

PLACEHOLDER_CATALOG = "{{catalogId}}"
PLACEHOLDER_PACKAGE = "{{accessPackageId}}"
EXAMPLE_PREFIX = "00000000-0000-0000-0000-"


def group(gid):
    return {"@odata.type": "#microsoft.graph.groupMembers", "groupId": gid}


MANAGER = {"@odata.type": "#microsoft.graph.requestorManager", "managerLevel": 1}
SPONSORS = {"@odata.type": "#microsoft.graph.internalSponsors"}


def needs_for(pkg):
    """Which group parameters a package needs, given its approval and reviewer."""
    need = set()
    if pkg["approval"] in ("manager", "sponsor"):
        need.add("approver_group_id")
    if pkg["approval"] == "two_stage":
        need.update({"approver_group_id", "security_approver_group_id"})
    if pkg["reviewer"] == "owner":
        need.add("security_approver_group_id")
    return need


def incompatible_pairs(packages):
    """Entra ID checks one direction per entry, so every pair is written both ways."""
    pairs = set()
    for pkg in packages:
        for other in pkg.get("incompatible_with", []):
            pairs.update({(pkg["id"], other), (other, pkg["id"])})
    unknown = {p for pair in pairs for p in pair} - {pkg["id"] for pkg in packages}
    if unknown:
        raise SystemExit("error: incompatible_with names unknown package(s): " + ", ".join(sorted(unknown)))
    return [{"package": a, "incompatibleWith": b} for a, b in sorted(pairs)]


def approval_settings(pkg, params, approval_on):
    if pkg["approval"] == "none" or not approval_on:
        return {"isApprovalRequiredForAdd": False, "isApprovalRequiredForUpdate": False, "stages": []}
    fallback = [group(params["approver_group_id"])]

    def stage(primary, justification):
        return {"durationBeforeAutomaticDenial": "P7D", "isApproverJustificationRequired": justification,
                "isEscalationEnabled": False, "durationBeforeEscalation": "PT0S",
                "primaryApprovers": primary, "fallbackPrimaryApprovers": fallback,
                "escalationApprovers": [], "fallbackEscalationApprovers": []}

    if pkg["approval"] == "manager":
        stages = [stage([MANAGER], False)]
    elif pkg["approval"] == "sponsor":
        stages = [stage([SPONSORS], False)]
    else:
        stages = [stage([MANAGER], False), stage([group(params["security_approver_group_id"])], True)]
    return {"isApprovalRequiredForAdd": True, "isApprovalRequiredForUpdate": pkg["approval"] == "two_stage", "stages": stages}


def review_settings(pkg, params, start):
    if pkg["reviewer"] == "manager":
        primary = [MANAGER]
    elif pkg["reviewer"] == "sponsor":
        primary = [SPONSORS]
    elif params.get("security_approver_group_id"):
        primary = [group(params["security_approver_group_id"])]
    else:
        primary = [MANAGER]  # only reachable with --lab, production stops before this
    fallback = [group(params["reviewer_group_id"])] if params.get("reviewer_group_id") else []
    auto = pkg["kind"] in ("baseline", "department")
    return {
        "isEnabled": True,
        "expirationBehavior": "keepAccess" if auto else "removeAccess",
        "isRecommendationEnabled": True,
        "isReviewerJustificationRequired": not auto,
        "isSelfReview": False,
        "schedule": {
            "startDateTime": f"{start}T06:00:00.000Z",
            "expiration": {"duration": "P14D", "type": "afterDuration"},
            "recurrence": {
                "pattern": {"type": "absoluteMonthly", "interval": max(1, round(pkg["review_days"] / 30)),
                            "month": 0, "dayOfMonth": 0, "daysOfWeek": []},
                "range": {"type": "noEnd", "numberOfOccurrences": 0},
            },
        },
        "primaryReviewers": primary,
        "fallbackReviewers": fallback,
    }


def expiration(pkg):
    if pkg["expiry_days"]:
        return {"type": "afterDuration", "duration": f"P{pkg['expiry_days']}D"}
    return {"type": "noExpiration"}


def render_policy(pkg, standard, params, start, approval_on):
    base = {"displayName": f"{pkg['name']} policy", "description": f"Managed from the lifecycle standard, kind {pkg['kind']}",
            "expiration": expiration(pkg), "reviewSettings": review_settings(pkg, params, start),
            "accessPackage": {"id": PLACEHOLDER_PACKAGE}}
    if pkg["kind"] in ("baseline", "department"):
        rule = pkg.get("membership_rule") or f"(user.department -eq \"{pkg['department']}\") and (user.accountEnabled -eq true)"
        grace = 0 if pkg["kind"] == "baseline" else standard["mover"]["department_package_grace_days"]
        base.update({
            "allowedTargetScope": "specificDirectoryUsers",
            "specificAllowedTargets": [{"@odata.type": "#microsoft.graph.attributeRuleMembers",
                                        "description": f"Rule for {pkg['name']}", "membershipRule": rule}],
            "automaticRequestSettings": {"requestAccessForAllowedTargets": True,
                                         "removeAccessWhenTargetLeavesAllowedTargets": True,
                                         "gracePeriodBeforeAccessRemoval": f"P{grace}D"},
        })
        return base
    base.update({
        "allowedTargetScope": "allConfiguredConnectedOrganizationUsers" if pkg["kind"] == "guest" else "allMemberUsers",
        "specificAllowedTargets": [],
        "requestorSettings": {"enableTargetsToSelfAddAccess": True, "enableTargetsToSelfUpdateAccess": False,
                              "enableTargetsToSelfRemoveAccess": True, "allowCustomAssignmentSchedule": False,
                              "enableOnBehalfRequestorsToAddAccess": False, "enableOnBehalfRequestorsToUpdateAccess": False,
                              "enableOnBehalfRequestorsToRemoveAccess": False, "onBehalfRequestors": []},
        "requestApprovalSettings": approval_settings(pkg, params, approval_on),
    })
    return base


def task(name, desc, tid, category, args=None, cont=True):
    return {"category": category, "continueOnError": cont, "displayName": name, "description": desc,
            "isEnabled": True, "taskDefinitionId": tid, "arguments": args or []}


def workflow(name, desc, category, trigger, tasks, scope, schedule):
    return {"category": category, "displayName": name, "description": desc, "isEnabled": True,
            "isSchedulingEnabled": schedule,
            "executionConditions": {"@odata.type": "#microsoft.graph.identityGovernance.triggerAndScopeBasedConditions",
                                    "scope": {"@odata.type": "#microsoft.graph.identityGovernance.ruleBasedSubjectSet", "rule": scope},
                                    "trigger": trigger},
            "tasks": tasks}


def timed(attr, days):
    return {"@odata.type": "#microsoft.graph.identityGovernance.timeBasedAttributeTrigger",
            "timeBasedAttribute": attr, "offsetInDays": days}


def render_workflows(standard, params, schedule):
    j, lv = standard["joiner"], standard["leaver"]
    scope = params.get("workflow_scope_rule") or "(userType eq 'Member')"
    return {
        "joiner-prehire": workflow(
            "Joiner: pre-hire", "Temporary Access Pass to the manager and a welcome email before the start date", "joiner",
            timed("employeeHireDate", -j["prehire_days"]),
            [task("Generate TAP and send to manager", "Temporary Access Pass emailed to the manager", "1b555e50-7f65-41d5-b514-5894a026d10d", "joiner",
                  [{"name": "tapLifetimeMinutes", "value": str(j["tap_lifetime_minutes"])},
                   {"name": "tapIsUsableOnce", "value": str(j["tap_usable_once"]).lower()}]),
             task("Send welcome email", "Welcome email to the new hire", "70b29d51-b59a-4773-9280-8841dfd3f2ea", "joiner")],
            scope, schedule),
        "mover-department": workflow(
            "Mover: department change", "Tell the manager when the department changes. Department packages move by rule.", "mover",
            {"@odata.type": "#microsoft.graph.identityGovernance.attributeChangeTrigger", "triggerAttributes": [{"name": "department"}]},
            [task("Notify manager of move", "Email to the manager of the moved user", "aab41899-9972-422a-9d97-f626014578b7", "mover", cont=False)],
            scope, schedule),
        "leaver-day0": workflow(
            "Leaver: leave date", "Disable, revoke sessions and remove every access package on the leave date", "leaver",
            timed("employeeLeaveDateTime", 0),
            [task("Disable user account", "Disable the account", "1dfdfcc7-52fa-4c2e-bf3a-e3919cc12950", "joiner,leaver"),
             task("Revoke all refresh tokens", "Revoke refresh tokens and browser sessions", "509589a4-0466-4471-829e-49c5e502bdee", "leaver,mover"),
             task("Cancel pending access package requests", "Cancel requests still waiting for approval", "498770d9-bab7-4e4c-b73d-5ded82a1d0b3", "leaver"),
             task("Remove all access package assignments", "Remove every access package assignment", "42ae2956-193d-4f39-be06-691b8ac4fa1d", "leaver,mover"),
             task("Remove user from all groups", "Remove all group memberships", "b3a31406-2a15-4c9a-b25b-a658fa5f07fc", "leaver"),
             task("Remove user from all Teams", "Remove all Teams memberships", "81f7b200-2816-4b3b-8c5d-dc556f07b024", "leaver")],
            scope, schedule),
        "leaver-licences": workflow(
            "Leaver: remove licences", f"Remove licences {lv['licence_removal_days']} days after the leave date", "leaver",
            timed("employeeLeaveDateTime", lv["licence_removal_days"]),
            [task("Remove all licences", "Remove all licences assigned to the user", "8fa97d28-3e52-4985-b3a9-a1126f9b8b4e", "leaver")],
            scope, schedule),
        "leaver-delete": workflow(
            "Leaver: delete account", f"Delete the account {lv['delete_after_days']} days after the leave date", "leaver",
            timed("employeeLeaveDateTime", lv["delete_after_days"]),
            [task("Delete user account", "Delete the account", "8d18588d-9ad3-4c0f-99d0-ec215f0e3dff", "leaver", cont=False)],
            scope, schedule),
    }


def write_json(path, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(body, fh, indent=2)
        fh.write("\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("standard")
    ap.add_argument("params")
    ap.add_argument("--out", required=True)
    ap.add_argument("--lab", action="store_true")
    ap.add_argument("--schedule", action="store_true")
    ap.add_argument("--today")
    args = ap.parse_args(argv)

    standard = L.load_json(args.standard)
    params = L.load_json(args.params)
    start = str(L.add_days(L.today_or(args.today), 14))

    approval_on = {}
    missing = []
    for pkg in standard["packages"]:
        lacking = sorted(n for n in needs_for(pkg) if not params.get(n))
        approval_on[pkg["id"]] = not lacking
        if lacking:
            missing.append((pkg["id"], lacking))
    groups = params.get("package_groups") or {}
    no_group = [pkg["id"] for pkg in standard["packages"] if not groups.get(pkg["id"])]
    pairs = incompatible_pairs(standard["packages"])
    if (missing or no_group) and not args.lab:
        for pid, lacking in missing:
            print(f"error: {pid} needs {', '.join(lacking)} in the params file", file=sys.stderr)
        for pid in no_group:
            print(f"error: {pid} grants nothing, put its group in package_groups in the params file", file=sys.stderr)
        print("fix the params, or use --lab to switch approval off and leave the groups out for these packages", file=sys.stderr)
        return 2

    os.makedirs(args.out, exist_ok=True)
    for marker in ("LAB", "EXAMPLE_IDS"):
        path = os.path.join(args.out, marker)
        if os.path.exists(path):
            os.remove(path)

    has_guest = any(p["kind"] == "guest" for p in standard["packages"])
    cat = standard["catalog"]
    write_json(os.path.join(args.out, "catalog.json"),
               {"displayName": cat["name"], "description": cat["description"], "isExternallyVisible": has_guest})
    order = ["catalog.json"]
    for pkg in standard["packages"]:
        folder = os.path.join("packages", pkg["id"])
        write_json(os.path.join(args.out, folder, "package.json"),
                   {"displayName": pkg["name"], "description": f"{pkg['kind']} package for {pkg['audience']}s",
                    "isHidden": pkg["kind"] in ("baseline", "department"), "catalog": {"id": PLACEHOLDER_CATALOG}})
        write_json(os.path.join(args.out, folder, "policy.json"),
                   render_policy(pkg, standard, params, start, approval_on[pkg["id"]]))
        order.append(f"{folder}/package.json")
        # The group goes in before the policy: a policy with a rule starts assigning people at once.
        resource = os.path.join(args.out, folder, "resource.json")
        if groups.get(pkg["id"]):
            write_json(resource, {"originId": groups[pkg["id"]], "originSystem": "AadGroup"})
            order.append(f"{folder}/resource.json")
        elif os.path.exists(resource):
            os.remove(resource)  # left over from an earlier render into the same folder
        order.append(f"{folder}/policy.json")
    write_json(os.path.join(args.out, "incompatible.json"), pairs)
    order.append("incompatible.json")
    for name, body in render_workflows(standard, params, args.schedule).items():
        write_json(os.path.join(args.out, "workflows", f"{name}.json"), body)
        order.append(f"workflows/{name}.json")
    write_json(os.path.join(args.out, "manifest.json"), {"order": order})

    notes = []
    lab = []
    if missing:
        lab.append("approval is off for: " + ", ".join(p for p, _ in missing))
    if no_group:
        lab.append("no group, so nothing is granted by: " + ", ".join(no_group))
    if lab:
        open(os.path.join(args.out, "LAB"), "w").write("; ".join(lab) + "\n")
        notes.append("LAB build, " + "; ".join(lab))
    if any(str(v).startswith(EXAMPLE_PREFIX) for v in [*params.values(), *groups.values()]):
        open(os.path.join(args.out, "EXAMPLE_IDS"), "w").write("params hold example IDs\n")
        notes.append("params still hold the example IDs, the build cannot be applied")
    print(f"rendered catalog, {len(standard['packages'])} access package(s) with groups and policies, {len(pairs)} incompatible rule(s) and {len(render_workflows(standard, params, False))} workflow(s) into {args.out}")
    for n in notes:
        print("note: " + n)
    if not args.schedule:
        print("note: workflows are rendered with scheduling off, run them on demand first (runbook 02)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
