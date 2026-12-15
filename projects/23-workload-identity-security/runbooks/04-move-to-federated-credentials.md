# 4. Move pipelines and clusters to federated credentials

Goal: CI/CD and Kubernetes workloads exchange a short-lived token and hold no secret.

1. GitHub Actions: add a federated credential to the app registration or to a user-assigned managed identity. Pin the subject to an environment (`repo:contoso/platform:environment:prod`) or to a protected branch. Never to a whole repository or a pull request (`FC-04`), and never with a wildcard (`FC-01`). Use the audience `api://AzureADTokenExchange`.
2. Azure DevOps: create the service connection with workload identity federation and record its issuer and subject.
3. AKS: enable the OIDC issuer and workload identity on the cluster, annotate the service account, and create the federated credential on a user-assigned managed identity. The Bicep module takes the issuer URL and service account as parameters.
4. Check the credentials against the standard:

   ```bash
   python3 scripts/federation_check.py config/workload-standard.json exports/apps.json
   ```

5. Run the pipeline once with the federated login, then remove the secret from the secret store and from the app (`FC-05`).

Done when the federation check has no findings and no pipeline variable still holds a client secret.
