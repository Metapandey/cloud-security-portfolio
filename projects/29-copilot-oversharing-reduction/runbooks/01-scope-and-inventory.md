# 1. Scope and inventory

Goal: know which sites, OneDrive accounts and teams are in scope, who owns each one, and how many of them Copilot can already reach.

1. Name the sponsor, the privacy or compliance owner and one IT lead. Write down which Copilot licences are already given, and to whom.
2. Check the licences. The data access governance reports and Restricted Content Discovery need SharePoint Advanced Management, and the reports need the SharePoint Advanced Management Administrator role.
3. Collect the site list. It changes nothing.

   ```powershell
   ./scripts/collect-oversharing-data.ps1 -AdminUrl https://contoso-admin.sharepoint.example -OutFile site-list.csv -StartReports
   ```
4. Fill the empty columns of `site-list.csv`:

   | Column | Where it comes from |
   |---|---|
   | `items`, `sensitive_items` | Content Explorer counts, or the labelled files report |
   | `everyone_except_external` | The Everyone except external users report: 1 if the site is on it |
   | `org_wide_links`, `anyone_links` | The sharing links report |
   | `guests`, `members` | The site permissions report |
   | `copilot_cited_30d` | Query Q-01 |
5. Check that every row has a number in every column. The assessment stops and names the line if one is empty.
6. Keep the filled file out of any repository. It holds real site addresses.

Done when every site has a row, and every row has a number in every column.
