#!/usr/bin/env python3
"""Write the synthetic sample files: a current export, a previous export and an exception register.

Everything is made up. The tenant is contoso.example with an all-zero tenant ID. The settings are chosen
so the checker gives a mix of PASS, FAIL and EXCEPTION, and the register shows an active, an expired, an
invalid and a stale exception. Run from the project folder: python3 scripts/make_sample_data.py
"""
import copy
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

current = {
    "tenant": {"name": "Contoso (synthetic)", "id": "00000000-0000-0000-0000-000000000000",
               "collected": "2026-12-14T09:00:00Z"},
    "exchange": {
        "autoForwardingMode": "Automatic",
        "smtpClientAuthDisabled": False,
        "oauth2ClientProfileEnabled": True,
        "domains": [
            {"name": "contoso.example", "dkimEnabled": True, "dmarcPolicy": "reject"},
            {"name": "contoso-events.example", "dkimEnabled": False, "dmarcPolicy": "none"},
            {"name": "contoso-legacy.example", "dkimEnabled": True, "dmarcPolicy": "missing"},
        ],
        "domainsWithoutDkim": ["contoso-events.example"],
        "domainsBelowDmarcQuarantine": ["contoso-events.example", "contoso-legacy.example"],
        "riskyTransportRules": [],
        "presetSecurityPolicy": "None",
        "mailboxCount": 250,
        "popImapMailboxPercent": 12.4,
    },
    "sharepoint": {
        "sharingCapability": "ExternalUserSharingOnly",
        "oneDriveSharingCapability": "ExternalUserSharingOnly",
        "defaultSharingLinkType": "AnonymousAccess",
        "anyoneLinkExpiryDays": None,
        "domainRestrictionMode": "None",
        "requireAcceptingAccountMatch": True,
        "guestExpiryDays": None,
        "legacyAuthProtocolsEnabled": False,
        "preventExternalResharing": True,
        "unmanagedDeviceControl": "AllowFullAccess",
    },
    "teams": {
        "federationMode": "AllowAllKnownDomains",
        "consumerAccessAllowed": False,
        "anonymousCanStartMeeting": False,
        "autoAdmittedUsers": "Everyone",
        "thirdPartyStorageEnabled": ["DropBox", "GoogleDrive"],
    },
    "entra": {
        "securityDefaultsEnabled": False,
        "caMfaPolicyEnabled": True,
        "allowInvitesFrom": "adminsAndGuestInviters",
        "guestUserAccess": "limited",
        "groupCreationRestricted": False,
        "userConsent": "all",
        "adminConsentWorkflowEnabled": True,
    },
    "audit": {
        "unifiedAuditLogEnabled": True,
        "retentionDays": 180,
        "auditBypassMailboxes": ["svc-archive@contoso.example", "svc-scan@contoso.example"],
        "alertPolicies": ["Creation of forwarding/redirect rule", "Elevation of Exchange admin privilege"],
    },
}

# The same tenant four weeks earlier. Four controls regressed, one improved and three settings moved
# without changing the result.
previous = copy.deepcopy(current)
previous["tenant"]["collected"] = "2026-11-16T09:00:00Z"
previous["exchange"]["autoForwardingMode"] = "Off"
previous["exchange"]["domainsWithoutDkim"] = ["contoso-events.example", "contoso-legacy.example"]
previous["exchange"]["popImapMailboxPercent"] = 21.0
previous["sharepoint"]["domainRestrictionMode"] = "AllowList"
previous["teams"]["anonymousCanStartMeeting"] = True
previous["teams"]["autoAdmittedUsers"] = "EveryoneInCompany"
previous["audit"]["alertPolicies"].append("Unusual volume of external file sharing")
previous["audit"]["auditBypassMailboxes"] = ["svc-archive@contoso.example"]
previous["entra"]["groupCreationRestricted"] = False
# AUD-05 is left out of both exports on purpose: the collector was not told about the diagnostic setting.

register = """exception_id,control_id,scope,reason,compensating_control,owner,approved_by,approved_on,expires_on,ticket
EX-001,EXO-02,Three warehouse label printers,Printers only support SMTP AUTH and cannot be replaced before the next hardware cycle,Printer mailboxes are in a transport rule that allows only internal recipients and a long random password is stored in the vault,IT Operations,Head of IT (example),2026-10-01,2027-03-30,CHG-1042
EX-002,SPO-04,Partner project sites,Open invitations needed while the partner list was agreed,Guests are reviewed monthly by the site owners,Project Office,Head of IT (example),2026-04-05,2026-09-30,CHG-0977
EX-003,SPO-09,Legal matter sites,Legal wanted outside counsel to reshare,Sites carry a restricted label,Legal Operations,Head of IT (example),2026-06-01,2026-12-01,CHG-1003
EX-004,TEAMS-05,Marketing team,The team shares large video files through a personal storage account,Reviewed by marketing manager,,Head of IT (example),2026-11-01,2027-02-01,CHG-1060
"""

def dump(name, obj):
    with open(os.path.join(ROOT, "data", name), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=2)
        fh.write("\n")

if __name__ == "__main__":
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    dump("m365-settings.sample.json", current)
    dump("m365-settings.previous.sample.json", previous)
    with open(os.path.join(ROOT, "data", "exception-register.sample.csv"), "w", encoding="utf-8") as fh:
        fh.write(register)
    print("wrote 3 sample files")
