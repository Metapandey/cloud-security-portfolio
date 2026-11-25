# Intune and Conditional Access for AVD

## Session host join

Join session hosts to Entra ID and enrol them in Intune automatically. Use a separate device group for session hosts, built on the naming prefix or a tag, so policies for pooled hosts do not mix with laptop policies.

## Intune policies for session hosts (settings, not a script dump)

| Area | Setting direction |
|---|---|
| Update rings | A pilot ring that receives updates first, then the main ring. Hosts also rebuild from a fresh image on a schedule. |
| Endpoint security | Defender antivirus on with exclusions for the FSLogix VHDX and related processes as the vendor documents. |
| Windows settings | Disable features that do not apply to multi session hosts, set the time zone, turn on Windows Hello for Business only if supported by the access pattern. |
| FSLogix | Push the same values as `fslogix/Set-FslogixConfig.ps1` from a settings catalog policy so drift is corrected. |
| Apps | Line of business apps packaged and assigned to the host group, never installed by hand on a live host. |
| Compliance | Compliance policy for the session host group, and a separate one for user endpoints. |

## Conditional Access

The file `conditional-access/avd-require-mfa-compliant.json` targets the Azure Virtual Desktop and Windows Cloud Login applications. It starts in report-only mode with a break glass group excluded.

1. Create the policy in report-only mode and let it run for at least one week of normal use.
2. Review the sign-in logs for users who would have been blocked, and the reason (no MFA, device not compliant, unsupported client).
3. Create a second policy for unmanaged and personal devices that allows browser access only, with MFA and no download or clipboard redirection, instead of excluding those users from protection.
4. Switch to enforced for a pilot group, then everyone.

The sign in frequency control forces a fresh sign in every 12 hours, which fits a working day. Adjust it to the customer's risk appetite.
