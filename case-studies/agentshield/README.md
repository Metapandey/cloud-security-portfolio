# AgentShield · The export that stayed blocked

**Should an approval survive a permission change?**

I built a local security lab to see what happens when access changes between a human’s approval and an agent’s action. I used Atlas, a fictional reporting assistant, and a simulated Microsoft Entra application inventory.

> Local lab · v1.8.2 · Synthetic records and test accounts

## One identity, three decisions

| Atlas request | Decision | Reason |
| --- | --- | --- |
| Read a training report | Allow | The policy and sample application grant both permit the read. |
| Export the report | Review | A different operator must confirm the purpose. |
| Read a mailbox | Block | The application requested mailbox access without receiving the grant. |

The important distinction is between asking for a permission and having it. Two requests can even share the same permission and still need different checks.

![Atlas has a report grant, an export requiring review and a mailbox permission that was only requested.](registry.png)

## What happened after approval

1. An administrator submitted the export. An analyst approved it from a separate account.
2. Before execution, I removed the reporting grant from the sample directory. The request changed to **Invalidated**.
3. I restored the grant. The old request stayed invalid and the option to execute it remained unavailable. The operator would need to submit a fresh request.

![Atlas’s approved export appears as Invalidated after its sample grant was withdrawn.](invalidated.png)

## What I learned

I tied the decision to the access the reviewer actually saw. Restoring access later should never silently reinstate an earlier approval.

**Scope.** This is a deterministic AI security control demo with synthetic identities. The directory change happened inside the lab. No live Microsoft tenant or language model was involved. A production design would also need to consider how quickly external permission changes reach the decision point.

## Related work

[Agent threat modeling](https://github.com/Metapandey/cloud-security-portfolio/tree/main/projects/46-ai-agent-threat-modeling) · [Zero Trust AI gateway](https://github.com/Metapandey/cloud-security-portfolio/tree/main/labs/A01-ai-gateway) · [Workload identities](https://github.com/Metapandey/cloud-security-portfolio/tree/main/projects/23-workload-identity-security)
