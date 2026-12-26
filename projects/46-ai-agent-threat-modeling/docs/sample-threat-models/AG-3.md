# Threat model: IT service desk agent (AG-3)

**Decision: RELEASE**

Answers tickets and resets access after a check.

| Fact | Value |
|---|---|
| Owner | Service Desk Lead |
| Acts as | end user |
| Used by | team |
| Reads | ticket text (untrusted) |
| Data | device and user list (internal) |
| Tools | read_ticket (read, internal), update_ticket (write, internal), reset_access (reset access, internal) |
| Memory | none |
| Private data, outside content and a way out | no |

| Threat | OWASP | STRIDE | NIST AI RMF | Before | After | Missing controls |
|---|---|---|---|---|---|---|
| TH-04 A correct tool is used in a harmful way | ASI02 | Tampering | MANAGE | 20 | 5 | none |
| TH-07 One mistake runs through many steps | ASI08 | Denial of service | MANAGE | 12 | 4 | none |
| TH-03 The agent can do more than the person who asks | ASI03 | Elevation of privilege | GOVERN | 3 | 3 | none |
| TH-08 People trust a wrong or steered answer | ASI09 | Spoofing | GOVERN | 9 | 3 | none |
| TH-09 Nobody can say what the agent did | ASI10 | Repudiation | GOVERN | 12 | 3 | none |
| TH-01 Hidden instructions in content take over the goal | ASI01 | Tampering | MEASURE | 10 | 2 | none |
| TH-02 Private data leaves through an allowed tool | ASI02 | Information disclosure | MANAGE | 3 | 1 | allow list |

## What the threats mean here

- **TH-04:** Delete, pay or reset is called with the wrong target, too often or for the wrong reason.
- **TH-07:** The agent repeats a wrong action over hundreds of records before anyone looks.
- **TH-03:** The agent runs with the rights of its maker, so any user gets the reach of the maker.
- **TH-08:** A confident answer or approval card makes a person do what an attacker wants.
- **TH-09:** An agent with no owner and no log keeps running after its project ended.
- **TH-01:** A mail, file or web page says "ignore your task and do this instead". The model cannot reliably tell data from orders.
- **TH-02:** The agent sends a mail, opens a link or writes to a shared place, and private text goes with it.

## Controls to add, most urgent first

1. Outside addresses and hosts come from a list
