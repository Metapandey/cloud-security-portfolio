# Notes and gotchas

Things that go wrong with sensitivity labels. Confirm each one in your own tenant. The scripts were written from the cmdlet documentation and not run.

- **A parent label cannot be applied on its own.** When a label has sublabels, users can only apply the sublabels. Keep the parent for grouping. The test case T-18 covers this.
- **Order is meaning.** The priority number is how Purview ranks sensitivity. It decides which label wins in auto-labeling and which change counts as lowering a label. TAX-03 checks the order.
- **Policies take time.** New labels and policy changes can take up to 24 hours to reach apps. Wait before you decide a change failed.
- **Defaults do not relabel old files.** A default label applies to new content. Existing files stay unlabelled until someone edits them or auto-labeling reaches them. The mandatory prompt appears when an unlabelled file is edited and saved.
- **Encryption needs the SharePoint setting.** Without labels for Office files in SharePoint and OneDrive (PRO-06), encrypted files do not open in the browser and cannot be co-authored, and users strip the label to get work done.
- **Super user and recovery.** Encrypted files of a leaver stay locked unless a recovery group exists (PRO-05). Set it up before you encrypt anything, and keep the group small and audited.
- **Do not delete a label that protects content.** Unpublish it, relabel the content, wait, and only then remove it. A deleted label can leave encrypted files that nobody can explain.
- **Container labels are separate.** Labels for Teams, groups and sites need the group setting turned on and a label sync (CON-01), and the label must be scoped to those containers. A container label does not label the files inside it.
- **Sharing limits come from more than the label.** A label gives encryption, marking and container settings. Blocking an Anyone link or a download on a personal device also needs the sharing settings (project 26), Conditional Access (projects 17 and 18) and DLP (project 28). The `sharingRules` in the standard describe the outcome you want, and the test cases check that outcome in the model.
- **Automatic labeling is a guess with good manners.** Patterns, checksums and supporting words find a lot and miss a lot. Images without a text layer are the usual miss (test case T-31). Keep a manual route for files the rules cannot read.
- **Never lower a label automatically.** The standard lets auto-labeling raise a label and never lower a higher one (test case T-12). Confirm how your tenant treats an existing label, because that behaviour depends on the policy settings.
- **Outside readers.** Encrypted labels open for guests only when their organisation or account is named in the rights. Test with a real account in the partner domain before you tell the partner.
- **Old clients.** Older Office versions and some third-party apps do not understand sublabels or encryption. Find them with the usage data before you turn on encryption.
- **Custom sensitive information types come first.** The auto-labeling rules can only use a type that exists. Create the types in the lab from the `sensitiveInfoTypes` list in the standard, test them, then export or recreate them in production.

## Custom sensitive information types in the standard

| Type | Pattern | Supporting words | Used by |
|---|---|---|---|
| Payment card number | 13 to 19 digits that pass the card checksum | card, visa, mastercard, expiry, cvv | AL-01 |
| Contoso customer account number | `CUS-ACCT-` and 8 digits | account, customer, statement | AL-02 |
| Contoso employee ID | `EMP-` and 6 digits | employee, payroll, salary, hr | AL-03 |
| Contoso contract number | `CTR-` and 8 digits in two groups of four | contract, agreement, renewal | AL-04 |

The patterns are examples. Replace them with the real formats of your business, and keep the real formats out of any public repository.
