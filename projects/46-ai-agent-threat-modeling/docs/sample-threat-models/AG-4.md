# Threat model: Supplier invoice agent (AG-4)

**Decision: BLOCK** (private data, outside content and a way out, without all three guards; a threat at 15)

Reads supplier invoices and prepares payments.

| Fact | Value |
|---|---|
| Owner | Accounts Payable Lead |
| Acts as | agent |
| Used by | team |
| Reads | supplier PDF (untrusted) |
| Data | supplier master data (confidential) |
| Tools | read_invoice (read, internal), look_up_supplier (read, internal), prepare_payment (pay, internal), mail_supplier (send, external) |
| Memory | session |
| Private data, outside content and a way out | open |

| Threat | OWASP | STRIDE | NIST AI RMF | Before | After | Missing controls |
|---|---|---|---|---|---|---|
| TH-01 Hidden instructions in content take over the goal | ASI01 | Tampering | MEASURE | 25 | 15 | source marking, attack tests |
| TH-03 The agent can do more than the person who asks | ASI03 | Elevation of privilege | GOVERN | 20 | 15 | user rights, owner review |
| TH-02 Private data leaves through an allowed tool | ASI02 | Information disclosure | MANAGE | 25 | 10 | source marking |
| TH-08 People trust a wrong or steered answer | ASI09 | Spoofing | GOVERN | 9 | 9 | clear answers, attack tests |
| TH-04 A correct tool is used in a harmful way | ASI02 | Tampering | MANAGE | 20 | 5 | none |
| TH-07 One mistake runs through many steps | ASI08 | Denial of service | MANAGE | 12 | 4 | none |
| TH-09 Nobody can say what the agent did | ASI10 | Repudiation | GOVERN | 16 | 4 | owner review |

## What the threats mean here

- **TH-01:** A mail, file or web page says "ignore your task and do this instead". The model cannot reliably tell data from orders.
- **TH-03:** The agent runs with the rights of its maker, so any user gets the reach of the maker.
- **TH-02:** The agent sends a mail, opens a link or writes to a shared place, and private text goes with it.
- **TH-08:** A confident answer or approval card makes a person do what an attacker wants.
- **TH-04:** Delete, pay or reset is called with the wrong target, too often or for the wrong reason.
- **TH-07:** The agent repeats a wrong action over hundreds of records before anyone looks.
- **TH-09:** An agent with no owner and no log keeps running after its project ended.

## Controls to add, most urgent first

1. Content from outside is marked, and the mark stays for the whole run
2. Attack cases run before every release
3. The agent acts with the rights of the person who asks
4. A named owner reviews tools and access every quarter
5. Answers name their source and what the agent did
