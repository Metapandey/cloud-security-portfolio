# 3. Move to a managed identity

Goal: a workload that runs on Azure holds no secret at all.

1. Pick the apps from `scripts/migration_plan.py` whose target is a managed identity, wave 1 first.
2. Deploy the identity. For a shared identity use the Bicep module. For a single Function App or VM, turn on the system-assigned identity instead:

   ```bash
   az deployment group create --resource-group rg-workload --template-file infra/workload-identity.bicep --parameters @infra/workload-identity.parameters.example.json
   ```

   Compile it first with `az bicep build --file infra/workload-identity.bicep`. Put your own values in a copy of the parameter file.
3. Give the identity the narrowest role on the narrowest scope that works, for example Key Vault Secrets User on one vault. Do not use Owner or Contributor at subscription scope (`MI-01`).
4. Change the code to use `DefaultAzureCredential`, or the host's own identity settings, and drop the client secret from configuration.
5. Run the workload and check the managed identity sign-in query (`queries/managed-identity-signins.kql`) shows it.
6. Leave the old secret in place for one release in case of rollback. Then remove it and the permissions on the old app registration.

Done when the workload runs for a full release on the managed identity and the old secret is gone.
