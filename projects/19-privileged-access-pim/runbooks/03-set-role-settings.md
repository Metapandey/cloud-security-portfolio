# 3. Set the role settings

Goal: every controlled role activates the way the standard says, for Microsoft Entra roles and for Azure roles.

## Microsoft Entra roles

1. Create the groups: tier 0 approvers (at least two people who are not the requesters), reviewers, and a fallback reviewer group.
2. Copy `config/params.example.json` to `params.json` and put your group IDs in it. If you use an authentication context for tier 0 activation, create the context and a Conditional Access policy that targets it (see project 18), then put its claim value in `TIER0_AUTH_CONTEXT_CLAIM`. An authentication context replaces the MFA prompt on activation, so the renderer drops MFA from the enabled rules for that tier.
3. Render and look at what will change:

   ```bash
   python3 scripts/render_pim_rules.py config/catalog.json params.json --out build
   ./scripts/deploy-pim-rules.sh build            # dry run
   ```

4. Apply to one tier 2 role first, then the rest:

   ```bash
   python3 scripts/render_pim_rules.py config/catalog.json params.json --out build --role "Helpdesk Administrator"
   ./scripts/deploy-pim-rules.sh build --apply
   ```

5. Activate that role once as an eligible user. Check the prompts, the window and the notification. Then render and apply the rest.

For a lab with no approver group, add `--lab`. Tier 0 approval is switched off, the build carries a `LAB` marker, and nothing else about the standard changes.

## Azure roles

The renderer does not write Azure resource role settings. Set the same values (window, approval, justification, ticket, MFA, eligibility length) in the Azure portal under Privileged Identity Management, Azure resources, Settings, or through the `roleManagementPolicies` endpoint of Azure Resource Manager. Then export them and let `pim_audit.py` compare them with the catalog.

## Done when

- `pim_audit.py` shows no `PA-04` or `PA-05` finding
- One activation per tier has been tested by a person
