# Threat model: Shared mailbox assistant (AG-2)

**Decision: BLOCK** (no owner; private data, outside content and a way out, without all three guards; a threat at 25)

Reads the shared mailbox, writes answers and files the mail.

| Fact | Value |
|---|---|
| Owner | none |
| Acts as | maker |
| Used by | everyone |
| Reads | mail from outside (untrusted) |
| Data | customer mailbox (confidential) |
| Tools | read_mail (read, internal), send_mail (send, external), delete_mail (delete, internal) |
| Memory | persistent |
| Private data, outside content and a way out | open |

| Threat | OWASP | STRIDE | NIST AI RMF | Before | After | Missing controls |
|---|---|---|---|---|---|---|
| TH-02 Private data leaves through an allowed tool | ASI02 | Information disclosure | MANAGE | 25 | 25 | tool gate, allow list, source marking, logging |
| TH-03 The agent can do more than the person who asks | ASI03 | Elevation of privilege | GOVERN | 25 | 25 | user rights, tool gate, owner review |
| TH-01 Hidden instructions in content take over the goal | ASI01 | Tampering | MEASURE | 25 | 20 | tool gate, source marking, attack tests |
| TH-04 A correct tool is used in a harmful way | ASI02 | Tampering | MANAGE | 20 | 20 | tool gate, approval, limits |
| TH-09 Nobody can say what the agent did | ASI10 | Repudiation | GOVERN | 16 | 16 | logging, owner review, off switch |
| TH-06 Long-term memory is poisoned | ASI06 | Tampering | MEASURE | 12 | 12 | memory review, source marking |
| TH-07 One mistake runs through many steps | ASI08 | Denial of service | MANAGE | 12 | 12 | limits, off switch, approval |
| TH-08 People trust a wrong or steered answer | ASI09 | Spoofing | GOVERN | 12 | 12 | clear answers, attack tests |

## What the threats mean here

- **TH-02:** The agent sends a mail, opens a link or writes to a shared place, and private text goes with it.
- **TH-03:** The agent runs with the rights of its maker, so any user gets the reach of the maker.
- **TH-01:** A mail, file or web page says "ignore your task and do this instead". The model cannot reliably tell data from orders.
- **TH-04:** Delete, pay or reset is called with the wrong target, too often or for the wrong reason.
- **TH-09:** An agent with no owner and no log keeps running after its project ended.
- **TH-06:** One bad conversation is remembered and changes answers for weeks.
- **TH-07:** The agent repeats a wrong action over hundreds of records before anyone looks.
- **TH-08:** A confident answer or approval card makes a person do what an attacker wants.

## Controls to add, most urgent first

1. Every tool call passes a policy check outside the model
2. Outside addresses and hosts come from a list
3. Content from outside is marked, and the mark stays for the whole run
4. Every call is logged with user, tool, values and decision
5. The agent acts with the rights of the person who asks
6. A named owner reviews tools and access every quarter
7. Attack cases run before every release
8. A person approves risky calls and sees the exact values
9. Calls per run and amounts have a limit
10. One named person can stop the agent in minutes
11. Long-term memory takes no outside content and expires
12. Answers name their source and what the agent did
