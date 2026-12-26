# Notes and gotchas

Things that go wrong with DLP, retention and oversharing clean-up. Confirm each one in your own tenant. The PowerShell scripts were written from the cmdlet documentation and not run.

- **Test mode is not a rollout.** A policy in test mode logs matches and blocks nothing. It is the right first step and a bad place to stay. DLP-02 fails after 30 days so a forgotten test mode shows up in the score.
- **Policies take time.** New policies and edits can take up to an hour or more to reach Exchange and up to a day for some SharePoint and Teams content. Wait before you decide a rule does not work.
- **Old files are not scanned on edit alone.** SharePoint and OneDrive DLP acts on content as it is created, shared or changed, and on files it has crawled. A file nobody touches may not match until it is next crawled. Use Content Explorer and the oversharing report for the old estate.
- **Confidence is a decision.** A number with the right shape and no supporting words has confidence 65 in the model. The standard blocks only at 75 or more, so test cases T-03, T-12 and T-14 are allowed through. That keeps false alarms down and misses some real data. A reader who disagrees changes the rule and the case together.
- **Count unique values, not repeats.** Ten copies of one card number are one card. Check how your tenant counts instances before you set a high count rule, and use distinct numbers in test files.
- **Teams and guests.** A chat with a guest counts as outside. A channel message in a shared channel can be seen by people in another tenant. Test with a real guest account.
- **Images and archives.** Text inside pictures, scanned PDFs and password protected archives is not scanned unless the tenant is set up for it. Test cases T-26 and T-27 record this. Keep a manual route for these files and block password protected attachments in mail flow.
- **Override is a choice, not a failure.** Block with override and a written reason is the right balance for card and account data. Read the reasons with query Q-02. Patient data and top labels have no override.
- **A label rule needs the labels.** The labelled content policy reads labels from project 27. Build them first, or the script skips those rules.
- **Retention that deletes is permanent.** Test the period on one site or one team first. A deleted chat is not in a recycle bin. The script creates delete policies disabled for this reason.
- **Holds beat deletion.** Content under an eDiscovery hold or a retention rule that keeps it is not deleted by a shorter policy. That is the right order, and it is why DSC-01 asks for old cases to be reviewed.
- **Retention labels need people.** A label no one picks protects nothing. Publish a short list, apply them automatically where you can, and keep the disposition reviewers named.
- **Anyone links vanish when you turn them off.** Existing Anyone links stop working when SHR-01 is applied. Run Q-03 and the oversharing report first, tell the owners, then change the setting.
- **Everyone except external users is sticky.** Removing it from the people picker (SHR-03) does not remove it from sites that already use it. The oversharing report lists those sites, and the fix is a named group per site.
- **Restricted content discovery and access control are separate tools.** They hide or restrict a site without changing its permissions. Use them as a stopgap while an owner cleans up, and record the date.
- **Content Explorer shows content.** Anyone in the viewer role can read the text of sensitive files. Keep the group small (DSC-02) and review it monthly.
- **eDiscovery searches are not free.** A search over every mailbox is slow and shows more than the question needs. Scope by date, people and site (see `searches/`) and record the case number.
- **Audit retention is a limit.** Audit records are kept for a fixed time that depends on the licence. Export what an investigation needs before it ages out.

## Custom sensitive information types in the standard

| Type | Kind | Pattern | Supporting words | Used by |
|---|---|---|---|---|
| Payment card number | PII | 13 to 19 digits that pass the card checksum | card, visa, mastercard, expiry, cvv | P1-R1 to P1-R3 |
| Contoso customer account number | PII | `CUS-ACCT-` and 8 digits | account, customer, statement | P2-R1 |
| Contoso national ID number | PII | `NID-` and 9 digits | national, identity, passport, tax | P2-R2 |
| Contoso patient reference number | PHI | `PAT-` and 7 digits | patient, diagnosis, clinic, treatment | P3-R1, P3-R2 |

The patterns are examples. Replace them with the real formats of your business, and keep the real formats out of any public repository.
