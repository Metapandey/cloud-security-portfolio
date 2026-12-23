# 3. Publish by ring

Goal: put labels in front of people in steps, so a wrong setting is found by twenty people and not two thousand.

Publishing scope is the lever. A label policy goes to a group, so the ring is a group.

| Ring | Who | Policy | Stay here until |
|---|---|---|---|
| 0 Pilot | IT, security and a few friendly teams | `Contoso-Labels-Pilot` | A week with no open label tickets |
| 1 Wave | One or two departments that handle sensitive data | `Contoso-Labels-AllStaff` on a wave group, or the same policy widened | Unlabelled share is falling and downgrade reasons look sensible |
| 2 Everyone | All staff | `Contoso-Labels-AllStaff` | Steady state |
| Side ring | Contractors and guests who work in your tenant | `Contoso-Labels-Contractors` | Reviewed with the partner owners |

1. Send `templates/user-notice.md` and `templates/user-guide.md` to the ring a week before.
2. Publish the policy to the ring group.

   ```powershell
   ./scripts/publish-labels.ps1 -Publish Pilot -PolicyGroup labels-pilot@contoso-lab.example -Apply
   ```

3. Labels reach apps within 24 hours. Do not judge the first day.
4. Switch on in this order, with a week between steps: default label, then labels visible, then the downgrade justification, then mandatory labeling, then auto-labeling in simulation, then auto-labeling enforced. Mandatory labeling comes late because it is the step users notice most.
5. Before enforcing an auto-labeling policy, read the simulation results, check a sample of matches by hand, and write the number of matches and the number you judged wrong in the change record.

   ```powershell
   ./scripts/publish-labels.ps1 -AutoLabel -EnforceAutoLabel -Apply
   ```

6. Run `queries/Q-02-label-adoption-by-day.kql` each week. If one label has nearly all the applications, people are accepting the default.
7. Rollback is to remove the group from the policy or the label from the policy. Labels already on files stay on them. Do not delete a label that protects content. Unpublish it.

Done when the all-staff policy is live, the checker has no High FAIL and the unlabelled share is below the target agreed in runbook 1.
