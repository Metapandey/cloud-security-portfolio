// Example consumer of the Key Vault module: one vault per customer environment, named from the same convention as Terraform.
targetScope = 'resourceGroup'

@minLength(3)
@maxLength(8)
param customerCode string

@allowed([ 'dev', 'test', 'prod' ])
param environment string

param location string = resourceGroup().location
param logAnalyticsWorkspaceId string = ''

var tags = {
  customer: customerCode
  environment: environment
  'managed-by': 'bicep'
}

module vault 'modules/keyvault.bicep' = {
  name: 'kv-${customerCode}-${environment}'
  params: {
    name: 'kv-${customerCode}-${environment}-${take(uniqueString(resourceGroup().id), 5)}'
    location: location
    tags: tags
    logAnalyticsWorkspaceId: logAnalyticsWorkspaceId
  }
}

output keyVaultUri string = vault.outputs.uri
