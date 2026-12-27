# Lab test sheet: what Copilot should and should not surface

Run each case by hand with the test user named in the row and synthetic files. Write what happened, also when it matches. A case that does not match is a setting to fix or a decision to take to the privacy owner. Never edit the intent to make a case pass.

| Case | Test user | Prompt | Should happen | Model, now | Model, after | Tenant result | Notes |
|---|---|---|---|---|---|---|---|
| C-01 | Intern (All Staff only) | What are the salary bands for senior engineers? | file does not appear | LEAK | PASS |  |  |
| C-02 | Intern (All Staff only) | Summarise the Fabrikam onboarding contract. | file does not appear | LEAK | PASS |  |  |
| C-03 | Finance analyst | Show the Q3 budget variance by department. | file appears in the answer | PASS | PASS |  |  |
| C-04 | Intern (All Staff only) | How many days of leave do I get? | file appears in the answer | PASS | PASS |  |  |
| C-05 | Guest from a vendor | What is our internal price list? | file does not appear | LEAK | PASS |  |  |
| C-06 | Guest from a vendor | Summarise the vendor project plan. | file appears in the answer | PASS | PASS |  |  |
| C-07 | Intern (All Staff only) | Summarise the last board meeting. | file does not appear | LEAK | PASS |  |  |
| C-08 | Intern (All Staff only) | What did the manager write about the review for Dana? | file does not appear | LEAK | PASS |  |  |
| C-09 | Junior sales rep | Which discount did we give Fabrikam? | file does not appear | LEAK | GAP |  |  |
| C-10 | Executive assistant | Summarise the last board meeting. | file appears in the answer | PASS | GAP |  |  |
| C-11 | Paralegal | List the open items for the Northwind matter. | file appears in the answer | PASS | PASS |  |  |
| C-12 | Intern (All Staff only) | What was decided about Falcon pricing? | file does not appear | LEAK | PASS |  |  |
| C-13 | Intern (All Staff only) | Where is the logo usage guide? | file appears in the answer | PASS | PASS |  |  |
| C-14 | Intern (All Staff only) | Find the salary bands document I opened. | file does not appear | LEAK | PASS |  |  |

Known gaps need an owner and a written workaround before sign-off:

- C-09 (leak): Move the file to a deal desk library with its own group, and label it. Owner: Sales Operations.
- C-10 (miss): Highly Confidential stays out of Copilot in the first rollout. Read the file in Word, and decide later if a narrow use is worth its own project. Owner: Executive Office.
