# 4. Reduce oversharing

Goal: cut the number of sites that more people can reach than should, starting with the ones that hold sensitive data.

1. Run the report on the real inventory and save the output with the date.

   ```bash
   python3 scripts/oversharing_report.py config/dlp-standard.json sharing-inventory.csv --csv ranked.csv --markdown report.md
   ```

2. Work the Critical tier first, then High. For each site send the owner `templates/site-owner-review.md` with the first action from the report. A site with no owner goes to the department head, then to the archive path if nobody claims it.
3. Do the actions in this order, because each one removes more exposure than the next:
   - remove Anyone links and re-share to named people
   - replace Everyone except external users with a named group
   - turn company-wide links into specific-people links
   - run a guest access review and remove idle guests
   - apply a sensitivity label to the site and the files that need one
   - name two site owners
   - archive or delete sites nobody uses
4. While an owner is slow, use a stopgap that hides content without changing permissions, such as restricted content discovery for the site. Write the date down. It is not the fix.
5. When the Anyone link count on sites with sensitive items is zero, change the tenant defaults so the problem does not grow back. Run `queries/Q-03-anyone-links-created.kql` first to see who will notice, then apply the settings one at a time.

   ```powershell
   ./scripts/publish-dlp.ps1 -TenantControls SHR-02,SHR-03,SHR-04 -Apply
   ./scripts/publish-dlp.ps1 -TenantControls SHR-01 -Apply     # existing Anyone links stop working
   ```

6. Run the report again each month. The goal is a falling count of Critical and High sites, not a perfect score.

Done when no Critical site is open, every High site has an owner and a date, and the tenant defaults are set.
