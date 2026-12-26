#!/usr/bin/env python3
"""Render Microsoft Graph request bodies that onboard applications to Entra ID single sign-on.

Usage:
  render_apps.py STANDARD APPS PARAMS --out DIR [--lab] [--block-default-inbound] [--today YYYY-MM-DD]

APPS is a list of application requests (config/apps.example.json). Every request is checked
against the standard first. One bad request stops the whole render and nothing is written.

Files written to DIR:
  manifest.json          ordered steps for apply_build.py, with the values each step captures
  apps/<key>/NN-*.json   one request body per step
  tenant/NN-*.json       guest and cross-tenant policy bodies
  EXAMPLE_IDS            marker when a group, owner or tenant ID is an all-zero placeholder
  LAB                    marker when --lab changed a production setting

Production behaviour is the default. In --lab an application with no group switches user
assignment off (so a lab with one person can sign in) and http://localhost redirects are allowed.
Secrets never go into the files: SCIM tokens are read from an environment variable at apply time.
Standard library only.
"""
import argparse
import json
import os
import re
import shutil
import sys
from datetime import timedelta

import ssolib as L

TEMPLATE = "8adf8e6e-67b2-4cf2-a259-e3dc5476c621"          # Microsoft Learn: custom (non-gallery) application template
GRAPH_APP = "00000003-0000-0000-c000-000000000000"
USER_READ = "e1fe6dd8-ba31-4d61-89e7-88639da4683d"         # User.Read, delegated
DEFAULT_ACCESS = "00000000-0000-0000-0000-000000000000"    # the default access app role, the same in every tenant
GUEST_ROLE = {"restricted": "2af84b1e-32c8-42b7-82bc-daa82404023b",
              "limited": "10dae51f-b6af-4016-8d66-8c2a99b929b3",
              "member": "a0b1b346-4d3e-4e8b-98f8-753987be4970"}
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")


def validate(app, std, params, lab):
    errs = []
    key = app.get("key", "")
    if not SLUG.match(key):
        errs.append("key must be lower case letters, digits and hyphens")
    proto = app.get("protocol")
    if proto not in std["protocols"]["preferred"]:
        errs.append(f"protocol '{proto}' is not in the standard ({', '.join(std['protocols']['preferred'])}). Legacy sign-in needs a recorded exception, see runbook 01")
    if len(app.get("owners", [])) < std["owners_min"]:
        errs.append(f"needs {std['owners_min']} owners, has {len(app.get('owners', []))}")
    groups = app.get("groups", [])
    for g in groups:
        if g not in params.get("groups", {}):
            errs.append(f"group '{g}' is not in params.groups")
    if not groups and not lab:
        errs.append("no group to assign. Name at least one, or use --lab to switch assignment off in a lab")
    if proto == "saml":
        ident = app.get("identifier", "")
        if not (ident.startswith("https://") or ident.startswith("urn:")):
            errs.append("SAML identifier must be an https URL or a urn")
        if not app.get("replyUrls"):
            errs.append("SAML needs at least one reply URL")
        for u in app.get("replyUrls", []):
            if not u.startswith("https://") or "*" in u:
                errs.append(f"reply URL {u} must be https with no wildcard")
        if not params.get("notificationEmail") and not lab:
            errs.append("params.notificationEmail is empty, nobody would hear about certificate expiry")
    if proto == "oidc":
        uris = app.get("redirectUris", [])
        if not uris:
            errs.append("OIDC needs at least one redirect URI")
        for u in uris:
            if "*" in u and not std["oidc"]["allow_wildcard_redirect"]:
                errs.append(f"redirect URI {u} has a wildcard")
            elif u.startswith("http://"):
                local = re.match(r"^http://(localhost|127\.0\.0\.1)(:\d+)?(/|$)", u)
                if not (local and lab and std["oidc"]["allow_localhost_http_in_lab"]):
                    errs.append(f"redirect URI {u} is not https")
            elif not u.startswith("https://"):
                errs.append(f"redirect URI {u} is not https")
        if app.get("platform", "web") not in ("web", "spa"):
            errs.append("platform must be web or spa")
    scim = app.get("scim")
    if scim:
        if not scim.get("baseUrl", "").startswith("https://"):
            errs.append("SCIM base URL must be https")
        if not scim.get("tokenEnv"):
            errs.append("SCIM needs tokenEnv, the name of the environment variable that holds the token")
    return errs


class Build:
    def __init__(self, out):
        self.out = out
        self.steps = []
        self.env = []

    def step(self, folder, name, method, path, body, desc, capture=None):
        rel = f"{folder}/{name}"
        full = os.path.join(self.out, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            json.dump(body, fh, indent=2)
            fh.write("\n")
        self.steps.append({"desc": desc, "method": method, "path": path, "body": rel, "capture": capture or {}})


def kref(oid):
    return {"@odata.id": f"https://graph.microsoft.com/v1.0/directoryObjects/{oid}"}


def render_app(b, app, std, params, lab, today):
    k, proto = app["key"], app["protocol"]
    folder = f"apps/{k}"
    groups = app.get("groups", [])
    require = bool(groups) or not lab
    n = [0]

    def nm(label):
        n[0] += 1
        return f"{n[0]:02d}-{label}.json"

    if proto == "saml":
        b.step(folder, nm("instantiate"), "POST", f"/applicationTemplates/{TEMPLATE}/instantiate", {"displayName": app["name"]},
               f"{k}: create the enterprise application from the custom template",
               {f"{k}.applicationId": "application.id", f"{k}.appId": "application.appId", f"{k}.servicePrincipalId": "servicePrincipal.id"})
        web = {"redirectUris": app["replyUrls"]}
        if app.get("logoutUrl"):
            web["logoutUrl"] = app["logoutUrl"]
        b.step(folder, nm("application"), "PATCH", f"/applications/{{{{{k}.applicationId}}}}", {"identifierUris": [app["identifier"]], "web": web},
               f"{k}: set entity ID and reply URLs")
        sp = {"preferredSingleSignOnMode": "saml", "appRoleAssignmentRequired": require}
        if params.get("notificationEmail"):
            sp["notificationEmailAddresses"] = [params["notificationEmail"]]
        if app.get("signOnUrl"):
            sp["loginUrl"] = app["signOnUrl"]
        b.step(folder, nm("service-principal"), "PATCH", f"/servicePrincipals/{{{{{k}.servicePrincipalId}}}}", sp,
               f"{k}: SAML mode, notification email, assignment required={require}")
        end = (today + timedelta(days=std["saml"]["certificate_lifetime_days"])).strftime("%Y-%m-%dT00:00:00Z")
        b.step(folder, nm("signing-certificate"), "POST", f"/servicePrincipals/{{{{{k}.servicePrincipalId}}}}/addTokenSigningCertificate",
               {"displayName": f"CN={app['name']}", "endDateTime": end}, f"{k}: create the SAML signing certificate",
               {f"{k}.thumbprint": "thumbprint"})
        b.step(folder, nm("activate-certificate"), "PATCH", f"/servicePrincipals/{{{{{k}.servicePrincipalId}}}}",
               {"preferredTokenSigningKeyThumbprint": f"{{{{{k}.thumbprint}}}}"}, f"{k}: make the new certificate the active one")
    else:
        platform = app.get("platform", "web")
        body = {"displayName": app["name"], "signInAudience": "AzureADMyOrg",
                "requiredResourceAccess": [{"resourceAppId": GRAPH_APP, "resourceAccess": [{"id": USER_READ, "type": "Scope"}]}]}
        if platform == "spa":
            body["spa"] = {"redirectUris": app["redirectUris"]}
        else:
            web = {"redirectUris": app["redirectUris"], "implicitGrantSettings": {"enableIdTokenIssuance": False, "enableAccessTokenIssuance": False}}
            if app.get("logoutUrl"):
                web["logoutUrl"] = app["logoutUrl"]
            body["web"] = web
        b.step(folder, nm("registration"), "POST", "/applications", body, f"{k}: create the app registration ({platform})",
               {f"{k}.applicationId": "id", f"{k}.appId": "appId"})
        b.step(folder, nm("service-principal"), "POST", "/servicePrincipals",
               {"appId": f"{{{{{k}.appId}}}}", "appRoleAssignmentRequired": require}, f"{k}: create the enterprise application, assignment required={require}",
               {f"{k}.servicePrincipalId": "id"})

    for oid in app["owners"]:
        b.step(folder, nm("owner-app"), "POST", f"/applications/{{{{{k}.applicationId}}}}/owners/$ref", kref(oid), f"{k}: add application owner")
        b.step(folder, nm("owner-sp"), "POST", f"/servicePrincipals/{{{{{k}.servicePrincipalId}}}}/owners/$ref", kref(oid), f"{k}: add enterprise application owner")
    for g in groups:
        b.step(folder, nm("assign"), "POST", f"/servicePrincipals/{{{{{k}.servicePrincipalId}}}}/appRoleAssignedTo",
               {"principalId": params["groups"][g], "resourceId": f"{{{{{k}.servicePrincipalId}}}}", "appRoleId": DEFAULT_ACCESS},
               f"{k}: assign group {g}")
    scim = app.get("scim")
    if scim:
        b.step(folder, nm("scim-job"), "POST", f"/servicePrincipals/{{{{{k}.servicePrincipalId}}}}/synchronization/jobs", {"templateId": "scim"},
               f"{k}: create the SCIM provisioning job (not started)", {f"{k}.jobId": "id"})
        b.step(folder, nm("scim-secrets"), "PUT", f"/servicePrincipals/{{{{{k}.servicePrincipalId}}}}/synchronization/secrets",
               {"value": [{"key": "BaseAddress", "value": scim["baseUrl"]}, {"key": "SecretToken", "value": f"{{{{env:{scim['tokenEnv']}}}}}"}]},
               f"{k}: store the SCIM URL and token from the environment")
        b.env.append(scim["tokenEnv"])


def render_tenant(b, apps, std, params, block_default):
    keys = {a["key"] for a in apps}
    b.step("tenant", "01-guest-settings.json", "PATCH", "/policies/authorizationPolicy",
           {"guestUserRoleId": GUEST_ROLE[std["b2b"]["guest_role"]], "allowInvitesFrom": std["b2b"]["invite_setting"]},
           "tenant: guest role and who may invite")
    for i, p in enumerate(params.get("partners", []), start=2):
        for a in p["apps"]:
            if a not in keys:
                raise SystemExit(f"error: partner {p['name']} names application '{a}' that is not in the request file")
        body = {"tenantId": p["tenantId"],
                "b2bCollaborationInbound": {
                    "usersAndGroups": {"accessType": "allowed", "targets": [{"target": "AllUsers", "targetType": "user"}]},
                    "applications": {"accessType": "allowed", "targets": [{"target": f"{{{{{a}.appId}}}}", "targetType": "application"} for a in p["apps"]]}},
                "inboundTrust": {"isMfaAccepted": bool(p.get("trustMfa", False)), "isCompliantDeviceAccepted": False,
                                 "isHybridAzureADJoinedDeviceAccepted": False}}
        b.step("tenant", f"{i:02d}-partner-{p['name'].lower()}.json", "POST", "/policies/crossTenantAccessPolicy/partners", body,
               f"tenant: partner policy for {p['name']}, named applications only")
    if block_default:
        body = {"b2bCollaborationInbound": {
            "usersAndGroups": {"accessType": "blocked", "targets": [{"target": "AllUsers", "targetType": "user"}]},
            "applications": {"accessType": "blocked", "targets": [{"target": "AllApplications", "targetType": "application"}]}}}
        b.step("tenant", "99-default-block.json", "PATCH", "/policies/crossTenantAccessPolicy/default", body,
               "tenant: block B2B inbound by default (only after every active partner has a policy)")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("standard")
    p.add_argument("apps")
    p.add_argument("params")
    p.add_argument("--out", required=True)
    p.add_argument("--lab", action="store_true")
    p.add_argument("--block-default-inbound", action="store_true")
    p.add_argument("--today")
    a = p.parse_args()
    std, req, params = L.load_json(a.standard), L.load_json(a.apps)["apps"], L.load_json(a.params)
    today = L.today_or(a.today)

    failed = False
    for app in req:
        for e in validate(app, std, params, a.lab):
            print(f"error: {app.get('key', '?')}: {e}", file=sys.stderr)
            failed = True
    if failed:
        print("nothing written", file=sys.stderr)
        sys.exit(2)

    if os.path.isdir(a.out):
        if not os.path.exists(os.path.join(a.out, "manifest.json")):
            sys.exit(f"error: {a.out} exists and is not a build folder")
        if os.path.exists(os.path.join(a.out, "applied.json")):
            sys.exit(f"error: {a.out} was applied at least partly and applied.json holds the IDs. Render into a new folder.")
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    b = Build(a.out)
    lab_notes = []
    for app in req:
        if a.lab and not app.get("groups"):
            lab_notes.append(f"{app['key']}: user assignment switched off because no group was given")
        render_app(b, app, std, params, a.lab, today)
    render_tenant(b, req, std, params, a.block_default_inbound)

    ids = [x for pr in params.get("partners", []) for x in [pr["tenantId"]]] + list(params.get("groups", {}).values()) + [o for ap in req for o in ap["owners"]]
    example = any(L.is_example_id(i) for i in ids)
    manifest = {"standard": std["name"], "displayNames": [x["name"] for x in req], "env": sorted(set(b.env)), "order": b.steps}
    with open(os.path.join(a.out, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    if example:
        open(os.path.join(a.out, "EXAMPLE_IDS"), "w").write("group, owner or tenant IDs are the all-zero examples\n")
    if lab_notes:
        open(os.path.join(a.out, "LAB"), "w").write("; ".join(lab_notes) + "\n")
    print(f"rendered {len(req)} application(s) and {len([s for s in b.steps if s['body'].startswith('tenant/')])} tenant policy call(s), {len(b.steps)} steps, into {a.out}")
    if example:
        print("note: params still hold the example IDs, the build cannot be applied")
    if lab_notes:
        print("note: LAB build, " + "; ".join(lab_notes))
    if b.env:
        print("note: apply needs these environment variables: " + ", ".join(sorted(set(b.env))))


if __name__ == "__main__":
    main()
