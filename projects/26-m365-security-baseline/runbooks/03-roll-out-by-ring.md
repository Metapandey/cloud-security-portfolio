# 3. Roll out by ring

Goal: make the changes without stopping mail, sharing or meetings that people rely on.

Controls marked `safe` in the standard rarely affect anyone and can go in one change. Controls marked `staged` can stop something, so they go ring by ring.

1. Preview the safe batch and read it.

   ```powershell
   ./scripts/apply-baseline.ps1 -TenantName contoso -Controls EXO-03,SPO-02,SPO-03,SPO-05,SPO-08,SPO-09,TEAMS-02,TEAMS-03,EXT-01,EXT-02,AUD-01,AUD-02
   ```

2. Raise a change from `templates/change-record.md`, then apply the batch with `-Apply` in the agreed window. Collect and check again.
3. For each staged control, find who is affected first.

   | Control | Look first | Tell users |
   |---|---|---|
   | EXO-01 forwarding | `queries/Q-01-forwarding-rules.kql` | People with forwarding rules, with a date |
   | EXO-02, EXO-08 SMTP AUTH, POP, IMAP | `queries/Q-06-legacy-protocol-use.kql` | Owners of devices and apps still using them |
   | SPO-01, SPO-04, SPO-06 sharing | `queries/Q-02-external-sharing-activity.kql` | Site owners with active external sharing |
   | SPO-07, SPO-10 legacy auth, unmanaged devices | Sign-in logs and a report-only Conditional Access policy | People on personal devices |
   | TEAMS-01, TEAMS-04 external access, lobby | Ask which partners chat with staff | Teams and meeting organisers |
   | DEF-02 user consent | Consent grants in the Entra admin centre | Anyone who has asked for app access |

4. Apply to the pilot group, wait a week, read the help desk tickets, then widen to the next ring. Use `templates/user-notice.md` for each ring.
5. For controls that need DNS or a decision (EXO-04, EXO-05, EXO-07, DEF-01, DEF-03), follow the fix in the standard and record the change.
6. Roll back with the undo file that `-Apply` wrote (`baseline-undo-<tenant>-<time>.json`). Preview first, then add `-Apply`. Use `-Controls` to put back only some settings.

   ```powershell
   ./scripts/apply-baseline.ps1 -TenantName contoso -Undo ./baseline-undo-contoso-20261214-090000.json
   ```

   Attach the file name to the change record. Do not commit the file, it can name mailboxes and partner domains. AUD-01 and AUD-02 are recorded but not undone, because that would switch auditing off.

Done when every control is PASS or has a valid exception, and the pilot ring had no unresolved tickets for a week.
