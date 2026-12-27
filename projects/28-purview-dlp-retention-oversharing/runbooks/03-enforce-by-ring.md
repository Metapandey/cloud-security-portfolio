# 3. Turn on enforcement ring by ring

Goal: move from logging to blocking without surprising anyone.

1. Send `templates/user-notice.md` to the ring a week before. Give the help desk the same text, the override rules and the name of the compliance contact.
2. Pick the order. Patient data and top-label rules first, because they have no override and a clear owner. Card rules next. Customer account rules last, because they match most often.
3. Ring 0 is the pilot group (mail and Teams only, `-PilotGroup`). The script builds a separate policy for them, with `-Pilot` at the end of its name, and switches only that one to enforce. The group must be a distribution or mail-enabled security group.

   ```powershell
   ./scripts/publish-dlp.ps1 -Policies DLP-P3 -PilotGroup dlp-pilot@contoso-lab.example -AlertAddress soc@contoso-lab.example -Enforce -Apply
   ```

4. Watch for a week. Count blocks, overrides and help desk tickets. A block that the user says was right is the goal. A block the user says was wrong is a tuning case.
5. Widen to all users. Policies for all users cover SharePoint and OneDrive too, so read the test-mode matches for those two first. Then run the same command without `-PilotGroup`, check that it works, and remove the pilot policy so each message is not matched twice.

   ```powershell
   ./scripts/publish-dlp.ps1 -Policies DLP-P3 -AlertAddress soc@contoso-lab.example -Enforce -Apply
   Remove-DlpCompliancePolicy -Identity Contoso-DLP-Patient-Information-Pilot
   ```

6. Repeat for the next policy. Do not enforce two new policies in the same week.
7. Check the standard with the exception register. A policy still scoped to a group needs an exception (DLP-08) with an end date.

   ```bash
   python3 scripts/check_dlp.py config/dlp-standard.json dlp-export.json --exceptions exception-register.csv --fail-on High
   ```

Done when every policy is in Enable mode for all users, or has an active exception with an owner and a date, and no ring had open tickets for a week.
