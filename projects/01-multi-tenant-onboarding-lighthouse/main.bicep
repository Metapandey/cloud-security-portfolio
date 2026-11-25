// Delegates access to a customer subscription to a managing tenant with Azure Lighthouse.
// Deploy this in the CUSTOMER tenant, at subscription scope.
targetScope = 'subscription'

@description('Name of the offer shown in the customer tenant under Service providers.')
param mspOfferName string

@description('Short description of what the managing tenant will do.')
param mspOfferDescription string

@description('Tenant ID of the managing (service provider) tenant.')
param managedByTenantId string

@description('Delegations: one object per group and role pair, using Entra group object IDs.')
param authorizations array

@description('Optional just-in-time roles that provider staff activate with MFA and approval. Leave empty for read-only offers.')
param eligibleAuthorizations array = []

resource registrationDefinition 'Microsoft.ManagedServices/registrationDefinitions@2022-10-01' = {
  name: guid(mspOfferName, managedByTenantId)
  properties: {
    registrationDefinitionName: mspOfferName
    description: mspOfferDescription
    managedByTenantId: managedByTenantId
    authorizations: authorizations
    eligibleAuthorizations: empty(eligibleAuthorizations) ? null : eligibleAuthorizations
  }
}

resource registrationAssignment 'Microsoft.ManagedServices/registrationAssignments@2022-10-01' = {
  name: guid(mspOfferName, managedByTenantId)
  properties: {
    registrationDefinitionId: registrationDefinition.id
  }
}

output registrationDefinitionId string = registrationDefinition.id
