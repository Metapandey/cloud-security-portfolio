// A user-assigned managed identity with optional federated credentials and an optional
// least-privilege role on one Key Vault. Everything optional is off by default, so a lab
// deploy needs only a resource group. Placeholder names, no secrets.
// Not compiled here: the Bicep CLI was not available when this was written. Run
// `az bicep build --file infra/workload-identity.bicep` before you deploy.
targetScope = 'resourceGroup'

@description('Name of the user-assigned managed identity.')
param identityName string = 'id-contoso-workload'

param location string = resourceGroup().location

@description('GitHub organisation for a federated credential. Leave empty to skip.')
param githubOrg string = ''

@description('GitHub repository for the federated credential.')
param githubRepo string = ''

@description('GitHub environment the workflow runs in. The subject is pinned to it.')
param githubEnvironment string = 'prod'

@description('OIDC issuer URL of an AKS cluster for workload identity. Leave empty to skip.')
param aksOidcIssuer string = ''

param aksNamespace string = 'default'
param aksServiceAccount string = 'workload'

@description('Key Vault to grant access on. Leave empty to create the identity with no role.')
param keyVaultName string = ''

@description('Role definition ID. Default is Key Vault Secrets User.')
param roleDefinitionId string = '4633458b-17de-408a-b874-0445c86b69e6'

var useGithub = !empty(githubOrg) && !empty(githubRepo)
var useAks = !empty(aksOidcIssuer)

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: identityName
  location: location
}

resource githubCredential 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = if (useGithub) {
  parent: identity
  name: 'github-${githubEnvironment}'
  properties: {
    issuer: 'https://token.actions.githubusercontent.com'
    subject: 'repo:${githubOrg}/${githubRepo}:environment:${githubEnvironment}'
    audiences: [
      'api://AzureADTokenExchange'
    ]
  }
}

// Federated credentials on one identity are written one at a time, so this waits for the first.
resource aksCredential 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = if (useAks) {
  parent: identity
  name: 'aks-${aksNamespace}-${aksServiceAccount}'
  properties: {
    issuer: aksOidcIssuer
    subject: 'system:serviceaccount:${aksNamespace}:${aksServiceAccount}'
    audiences: [
      'api://AzureADTokenExchange'
    ]
  }
  dependsOn: [
    githubCredential
  ]
}

resource vault 'Microsoft.KeyVault/vaults@2023-07-01' existing = if (!empty(keyVaultName)) {
  name: keyVaultName
}

resource vaultRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(keyVaultName)) {
  name: guid(vault.id, identity.id, roleDefinitionId)
  scope: vault
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleDefinitionId)
  }
}

output identityClientId string = identity.properties.clientId
output identityPrincipalId string = identity.properties.principalId
