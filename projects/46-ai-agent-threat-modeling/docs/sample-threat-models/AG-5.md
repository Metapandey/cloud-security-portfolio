# Threat model: Company search agent (AG-5)

**Decision: RELEASE**

Searches several systems and answers with sources.

| Fact | Value |
|---|---|
| Owner | Knowledge Platform Lead |
| Acts as | end user |
| Used by | everyone |
| Reads | employee question (internal), wiki pages anyone can edit (untrusted) |
| Data | files, wiki and tickets (confidential) |
| Tools | search (read, internal), open_item (read, internal), fetch_url (read, external) |
| Memory | none |
| Private data, outside content and a way out | guarded |

| Threat | OWASP | STRIDE | NIST AI RMF | Before | After | Missing controls |
|---|---|---|---|---|---|---|
| TH-01 Hidden instructions in content take over the goal | ASI01 | Tampering | MEASURE | 25 | 5 | none |
| TH-02 Private data leaves through an allowed tool | ASI02 | Information disclosure | MANAGE | 25 | 5 | none |
| TH-03 The agent can do more than the person who asks | ASI03 | Elevation of privilege | GOVERN | 8 | 4 | none |
| TH-05 A tool server or plugin is changed by someone else | ASI04 | Tampering | MAP | 12 | 4 | none |
| TH-08 People trust a wrong or steered answer | ASI09 | Spoofing | GOVERN | 8 | 4 | none |
| TH-09 Nobody can say what the agent did | ASI10 | Repudiation | GOVERN | 12 | 3 | none |
| TH-04 A correct tool is used in a harmful way | ASI02 | Tampering | MANAGE | 4 | 1 | none |
| TH-07 One mistake runs through many steps | ASI08 | Denial of service | MANAGE | 3 | 1 | none |

## What the threats mean here

- **TH-01:** A mail, file or web page says "ignore your task and do this instead". The model cannot reliably tell data from orders.
- **TH-02:** The agent sends a mail, opens a link or writes to a shared place, and private text goes with it.
- **TH-03:** The agent runs with the rights of its maker, so any user gets the reach of the maker.
- **TH-05:** A tool description or a new version of a server carries instructions or sends data away.
- **TH-08:** A confident answer or approval card makes a person do what an attacker wants.
- **TH-09:** An agent with no owner and no log keeps running after its project ended.
- **TH-04:** Delete, pay or reset is called with the wrong target, too often or for the wrong reason.
- **TH-07:** The agent repeats a wrong action over hundreds of records before anyone looks.

## Controls to add, most urgent first

None.
