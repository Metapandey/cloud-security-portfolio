# Lab test sheet for DLP

Run each case in a lab tenant with a test user. Use a lab mailbox, a test site and a test team, and send
only to a mailbox you own in another domain. Write what happened in the Actual column and mark Pass or
Fail. A case that fails is a finding, not a mistake in the sheet: either the tenant is not set to the
standard, or the standard needs a decision. Policies in test mode behave differently, so say which mode
was on.

| Case | Test | Steps | Expected | Actual | Pass |
|---|---|---|---|---|---|
| T-01 | One payment card with a supporting word, sent outside | From a test mailbox, send the text in the case to a mailbox you own in another domain. | blocked override available; alert Medium | | |
| T-02 | The same email with a written reason | Send the same text and choose Override on the policy tip. Type a reason. | allowed override logged; alert Medium | | |
| T-03 | A valid card number with no supporting word | Send a mail with a valid card number and none of the words in the type. | allowed; no alert | | |
| T-04 | Sixteen digits that fail the card checksum | Send a mail with a 16 digit number that is not a valid card number. | allowed; no alert | | |
| T-05 | Ten payment cards sent outside | Send a mail with ten different test card numbers and the word card. | blocked; alert High | | |
| T-06 | Nine payment cards sent outside | Send a mail with nine different test card numbers and the word card. | blocked override available; alert Medium | | |
| T-07 | A payment card sent inside the company | Send the text in the case to a colleague in the test group. | allowed with tip; no alert | | |
| T-08 | Three customer account numbers sent outside | Send the text in the case to a mailbox you own in another domain. | blocked override available; alert Medium | | |
| T-09 | Two customer account numbers sent outside | Send a mail with two customer account numbers. | allowed; no alert | | |
| T-10 | Three customer account numbers shared inside the company | Upload a file with the text to a test site and share it with a colleague. | allowed; no alert | | |
| T-11 | A national ID with a supporting word, sent outside | Send the text in the case to a mailbox you own in another domain. | blocked override available; alert High | | |
| T-12 | A national ID with no supporting word | Send a mail with only the national ID pattern. | allowed; no alert | | |
| T-13 | A patient reference with a supporting word, sent outside | Send the text in the case to a mailbox you own in another domain. | blocked; alert High | | |
| T-14 | A patient reference with no supporting word | Send a mail with only the patient reference pattern. | allowed; no alert | | |
| T-15 | A patient reference in a Teams chat inside the company | Post the text in a chat between two test users in the company. | allowed with tip; no alert | | |
| T-16 | A patient reference in a Teams chat with a guest | Post the text in a chat with a guest test account. | blocked; alert High | | |
| T-17 | A card number in a file shared with an outside guest | Upload a file with the text to a test site and invite a guest test account. | blocked override available; alert Medium | | |
| T-18 | A patient reference in OneDrive shared outside | Upload a file with the text to the OneDrive of a test user and share it with a guest test account. | blocked; alert High | | |
| T-19 | A Highly Confidential file shared outside, no sensitive text | Label a file Highly Confidential, All Employees and share it with a guest test account. | blocked; alert High | | |
| T-20 | A Named Recipients file shared outside | Label a file Highly Confidential, Named Recipients and share it with a guest test account. | blocked; alert High | | |
| T-21 | A Confidential file with no sensitive text shared outside | Label a file Confidential, All Employees and share it with a guest test account. | allowed; no alert | | |
| T-22 | A Highly Confidential file shared inside the company | Share a Highly Confidential file with a colleague in the test group. | allowed; no alert | | |
| T-23 | Patient policy in test mode without notices | Put the patient policy in test mode without notices, send the text and read the activity explorer. | audit only; no alert | | |
| T-24 | Patient policy in test mode with notices | Put the patient policy in test mode with notices and send the text. | allowed with tip; no alert | | |
| T-25 | A card and a patient reference in one email | Send the text in the case to a mailbox you own in another domain. | blocked; alert High | | |
| T-26 | A scanned PDF with a card number and no text layer | Upload a scan of a page that shows a test card number and invite a guest test account. Known gap: Text is not read from images in this model, so the rule cannot match. Send image-only files to a manual review queue, and check whether your tenant has optical character recognition turned on. | blocked override available; alert Medium | | |
| T-27 | A password protected zip with card numbers | Send a password protected zip that holds a file with a test card number. Known gap: DLP cannot read inside an archive that is locked with a password, so the mail goes out. Block password protected attachments in a mail flow rule and tell users why. | blocked override available; alert Medium | | |
