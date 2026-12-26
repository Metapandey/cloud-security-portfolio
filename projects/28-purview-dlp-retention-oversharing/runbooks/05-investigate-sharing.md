# 5. Investigate guest access and external sharing

Goal: answer "who outside the company could see this, since when, and did anything leave" with evidence, and decide what to do next.

1. Open a case record with `templates/investigation-case-note.md`. Write the question, who asked, the legal basis and the date range. Keep the scope as small as the question.
2. Start from the audit log. Run `queries/Q-04-guest-invites-and-external-shares.kql` for the date range and `queries/Q-03-anyone-links-created.kql` for the site. Save the output with the date.
3. List the guests with access to the site and who invited each one. Check each guest against the business need and the expiry (SHR-04).
4. Use a content search to find what was shared. Copy one of the files in `searches/`, set the site, people and dates, and run it in a search under an eDiscovery case. Review the count first, then the sample, then the items.
5. Check what DLP saw. Read the matches for the same people and dates with `queries/Q-01-dlp-matches-by-policy-and-day.kql` and the overrides with `queries/Q-02-dlp-overrides-by-user.kql`.
6. Decide the action and record it:
   - remove the guest or the link now, and tell the site owner
   - place a hold if the matter may need the content later (only with legal approval)
   - raise a security incident if the data left and should not have
   - tell the privacy lead if personal or health data was exposed, because a notification clock may start
7. Close the case with the finding, the actions, the evidence files and the date of the review. Remove any hold that is no longer needed (DSC-01).

Done when the question is answered with saved evidence, every action has an owner and a date, and the case is closed or on the review list.
