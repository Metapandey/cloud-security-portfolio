# Lab test sheet for sensitivity labels

Run each case in a lab tenant with a test user in the group named in the case. Write what happened in
the Actual column and mark Pass or Fail. A case that fails is a finding, not a mistake in the sheet:
either the tenant is not set to the standard, or the standard needs a decision.

| Case | Test | Steps | Expected | Actual | Pass |
|---|---|---|---|---|---|
| T-01 | New document by an employee | Sign in as an employee in SG-Labels-AllStaff. Create a blank Word document. | General; labelled | | |
| T-02 | New document by a pilot user | Sign in as a user in SG-Labels-Pilot. Create a blank Word document. | General; labelled | | |
| T-03 | New document by someone who has no label policy | Sign in as a user who is in no label group. Create a blank Word document. | no label; unlabelled | | |
| T-04 | Employee saves an old unlabelled file | Open an unlabelled file that existed before the rollout, change one word and save. | no label; prompt for label | | |
| T-05 | Payment card number with a supporting word | Upload a file that contains the text in the case to a test SharePoint site and wait for the auto-labeling policy to run. | HighlyConfidential / All Employees; labelled | | |
| T-06 | Sixteen digits that fail the card checksum | Upload a file with a 16 digit number that is not a valid card number. | no label; no match | | |
| T-07 | Three customer account numbers with supporting words | Upload a file with three customer account numbers and the words customer account statement. | Confidential / All Employees; labelled | | |
| T-08 | Two customer account numbers are below the count | Upload a file with only two customer account numbers. | no label; no match | | |
| T-09 | Six employee IDs with no supporting words | Upload a file that lists six employee IDs and nothing else. | no label; no match | | |
| T-10 | Five employee IDs in a payroll file | Upload a file with five employee IDs and the word payroll. | Confidential / All Employees; labelled | | |
| T-11 | Card data raises a Public label | Label a file Public by hand, add the text in the case, save and wait for the policy to run. | HighlyConfidential / All Employees; labelled | | |
| T-12 | Auto-labeling never lowers an existing label | Label a file Highly Confidential, add a contract number and the word agreement, wait for the policy to run. | HighlyConfidential / All Employees; kept existing | | |
| T-13 | Two matches, the higher label wins | Upload a file with a contract number, the word agreement, a valid card number and the word visa. | HighlyConfidential / All Employees; labelled | | |
| T-14 | Lowering a label without a reason | Open a Highly Confidential file, choose General and leave the reason empty. | HighlyConfidential / All Employees; justification required | | |
| T-15 | Lowering a label with a reason | Open a Highly Confidential file, choose General and type a reason. Check that the change appears in the audit log. | General; allowed logged | | |
| T-16 | Raising a label needs no reason | Open a Public file and choose Confidential, All Employees. | Confidential / All Employees; allowed | | |
| T-17 | A contractor cannot choose a label that is not published to them | Sign in as a contractor. Look for Highly Confidential, Named Recipients in the label picker. | General; label not available | | |
| T-18 | A parent label cannot be applied on its own | Open a General file and try to apply the Confidential parent. Only the sublabels should be choosable. | General; label not applicable | | |
| T-19 | Email with a Highly Confidential attachment | Write a new email, attach one General and one Highly Confidential file. Check the email label before sending. | HighlyConfidential / All Employees; inherited | | |
| T-20 | A higher email label is kept | Write an email, label it Highly Confidential, attach a Public file. The email label must not drop. | HighlyConfidential / All Employees; kept | | |
| T-21 | Anyone link on a Highly Confidential file | Try to create an Anyone link for a Highly Confidential file. | block | | |
| T-22 | Anyone link on a General file | Try to create an Anyone link for a General file. | block | | |
| T-23 | Partners file shared with the agreed partner domain | Share a Confidential, Partners file with a guest at partner.example and ask them to open it. | allow | | |
| T-24 | Partners file shared with another domain | Share a Confidential, Partners file with a guest at another domain and ask them to open it. | block | | |
| T-25 | All Employees file shared with a guest | Share a Confidential, All Employees file with a guest and ask them to open it. | block | | |
| T-26 | Confidential file on an unmanaged device | Open a Confidential, All Employees file from a personal laptop that is not enrolled. Try to download it. | web only | | |
| T-27 | Highly Confidential file on an unmanaged device | Open a Highly Confidential file from a personal laptop that is not enrolled. | block | | |
| T-28 | Named Recipients file sent to a named person | Apply Named Recipients, name one outside person when asked, send the file, and ask them to open it. | allow | | |
| T-29 | Named Recipients file opened by someone who was not named | Forward the same file to a person who was not named and ask them to open it. | block | | |
| T-30 | Valid card number with no supporting words | Upload a file that holds only a valid test card number and no words about cards, payments or expiry. | no label; no match | | |
| T-31 | Scanned PDF with a card number and no text layer | Upload a scanned image PDF that shows a card number and the word visa but has no text layer. Known gap: Text is not read from images in this model, so the rule cannot match. Send image-only files to a manual review queue. | HighlyConfidential / All Employees; labelled | | |
