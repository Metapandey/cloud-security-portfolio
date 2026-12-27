# 3. Hide, then fix, wave by wave

Goal: the worst sites are out of Copilot in two days, and every site is fixed at its owner's pace after that.

## Wave W0, day 0 to 2: hide

1. Preview what the script would change.

   ```powershell
   ./scripts/apply-interim-controls.ps1 -PlanCsv plan.csv
   ```
2. Apply it on a lab site first, then on the sites in the plan.

   ```powershell
   ./scripts/apply-interim-controls.ps1 -PlanCsv plan.csv -Apply
   ```
3. Remember what this does and does not do. The site leaves organisation-wide search and Copilot answers, and the files keep their permissions. A person who owns a file or opened it recently can still get it. OneDrive is not supported, so the plan removes the Anyone links there instead. Large sites can take days to update.
4. Tell the owners with `templates/site-owner-review.md`. A hidden site is a sign that a fix is due, not that the problem is solved.

## Waves W1 to W3: fix

For each site, the owner and the IT lead go through the actions in the plan:

| Action | How |
|---|---|
| A1 Remove Anyone links | Site sharing settings and the sharing links report. Set the site's own limit to people in the company, or to specific people. |
| A2 Replace Everyone except external users | Remove the group from the site and give access to a named group. Check the EEEU report afterwards. |
| A3 Company-wide links | Turn them into links for specific people, and keep a link only when the owner can say why. |
| A4 Default label and auto-labelling | Set a default label for the library. Run auto-labelling in simulation first, as in project 27. |
| A5 Guests | Run an access review. Remove every guest nobody approves. |
| A6 Owners | Name two owners. A site without one goes to the IT lead. |
| A7 Stale content | Archive or delete after the owner agrees. |

After each site: run the assessment again, then remove the hide with `-Remove`.

Done when the after score of every fixed site is Low, and the hide has been removed from it.
