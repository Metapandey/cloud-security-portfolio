# 1. Find the sensitive data

Goal: know what sensitive data you hold, where it sits and who can reach it, before any rule can block anyone.

1. Agree the data types with compliance and the business. Start with the four in `config/dlp-standard.json`: payment cards, customer account numbers, national IDs and patient references. Write the real formats in a private copy, never in this folder.
2. Create the custom sensitive information types in a lab tenant from the `sensitiveInfoTypes` list. Test each one on a file you made. Check that a near miss does not match (a 16 digit number that fails the card checksum) and that the supporting words change the confidence.
3. In the Microsoft Purview portal, open Content Explorer and filter by each type. Note the number of items and the sites, mailboxes and teams with the most hits. Do this as one of the few people in the viewer role (DSC-02), and do not copy text out of it.
4. Open the activity explorer to see how people already handle labelled and sensitive items.
5. Build the sharing inventory: one row per site with the columns in `data/sharing-inventory.sample.csv`. Take the sharing links and guest counts from the SharePoint Advanced Management reports, the item counts from Content Explorer and the owner from the site list. Keep the real file out of any repository.
6. Run the report to see where the sensitive data and the open sharing meet.

   ```bash
   python3 scripts/oversharing_report.py config/dlp-standard.json sharing-inventory.csv --top 15
   ```

7. Decide which sites to deal with first. A site with sensitive items and Anyone links or Everyone except external users comes before a large site with only company-wide links.

Done when the types are tested in the lab, the top sites by hits are known and the inventory file is built for the real tenant.
