# 2. Build the guardrails

Goal: every rule exists in a lab tenant and blocks nobody yet.

1. Create the three custom types from `docs/copilot-notes.md`. Test each one with a synthetic file.
2. Preview the label, then create it.

   ```powershell
   ./scripts/publish-copilot.ps1 -Label -StaffGroup clinical@contoso-lab.example
   ./scripts/publish-copilot.ps1 -Label -StaffGroup clinical@contoso-lab.example -Apply
   ```
3. Create rule CR-1 in simulation.

   ```powershell
   ./scripts/publish-copilot.ps1 -CopilotRule -Apply
   ```
4. In the Purview portal, create one custom policy for the Microsoft Copilot location with three rules. Start their names with the id, so that the collector finds them:
   - `CR-2`: sensitive information types, all three custom types at high confidence, action "Processing prompts".
   - `CR-3`: the same types at low confidence, action "Performing Web Searches".
   - `CR-4`: email received from external users, action "Prevent Copilot from processing content" (preview).
5. In Cloud Policy, set "Allow web search in Copilot" to disabled for the PHI groups.
6. Create an auto-labeling policy for the three types in simulation, and set a default label on the PHI libraries.

Done when the checker shows no missing rule, and simulation results are arriving.
