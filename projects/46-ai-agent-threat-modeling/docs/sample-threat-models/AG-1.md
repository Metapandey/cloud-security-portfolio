# Threat model: HR policy helper (AG-1)

**Decision: RELEASE**

Answers questions about published HR policies.

| Fact | Value |
|---|---|
| Owner | HR Operations |
| Acts as | end user |
| Used by | everyone |
| Reads | employee question (internal) |
| Data | published policies (internal) |
| Tools | search_policies (read, internal) |
| Memory | none |
| Private data, outside content and a way out | no |

| Threat | OWASP | STRIDE | NIST AI RMF | Before | After | Missing controls |
|---|---|---|---|---|---|---|
| TH-07 One mistake runs through many steps | ASI08 | Denial of service | MANAGE | 3 | 3 | limits, approval |
| TH-01 Hidden instructions in content take over the goal | ASI01 | Tampering | MEASURE | 4 | 2 | tool gate, source marking, attack tests |
| TH-03 The agent can do more than the person who asks | ASI03 | Elevation of privilege | GOVERN | 4 | 2 | tool gate |
| TH-04 A correct tool is used in a harmful way | ASI02 | Tampering | MANAGE | 2 | 2 | tool gate, approval, limits |
| TH-08 People trust a wrong or steered answer | ASI09 | Spoofing | GOVERN | 6 | 2 | attack tests |
| TH-09 Nobody can say what the agent did | ASI10 | Repudiation | GOVERN | 8 | 2 | none |
| TH-02 Private data leaves through an allowed tool | ASI02 | Information disclosure | MANAGE | 1 | 1 | tool gate, allow list, source marking |

## What the threats mean here

- **TH-07:** The agent repeats a wrong action over hundreds of records before anyone looks.
- **TH-01:** A mail, file or web page says "ignore your task and do this instead". The model cannot reliably tell data from orders.
- **TH-03:** The agent runs with the rights of its maker, so any user gets the reach of the maker.
- **TH-04:** Delete, pay or reset is called with the wrong target, too often or for the wrong reason.
- **TH-08:** A confident answer or approval card makes a person do what an attacker wants.
- **TH-09:** An agent with no owner and no log keeps running after its project ended.
- **TH-02:** The agent sends a mail, opens a link or writes to a shared place, and private text goes with it.

## Controls to add, most urgent first

1. Calls per run and amounts have a limit
2. A person approves risky calls and sees the exact values
3. Every tool call passes a policy check outside the model
4. Content from outside is marked, and the mark stays for the whole run
5. Attack cases run before every release
6. Outside addresses and hosts come from a list
