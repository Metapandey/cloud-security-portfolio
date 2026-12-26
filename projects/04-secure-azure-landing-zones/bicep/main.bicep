// Platform subscription: resource group, hub and spoke network, central logging,
// Key Vault, Defender for Cloud plans and subscription activity log export.
// Scope: subscription. Deploy with: az deployment sub create
targetScope = 'subscription'

@description('Azure region.')
param location string = 'westeurope'

@description('Short name used in resource names. Lower case letters and digits, 3 to 8 characters.')
@minLength(3)
@maxLength(8)
param prefix string = 'contoso'

@description('Deploy Azure Firewall in the hub and route spoke traffic through it. Costs money, so it is off by default.')
param deployFirewall bool = false

@description('Public host names the spokes may reach through the firewall on ports 80 and 443. Everything not listed is blocked.')
param allowedEgressFqdns array = [
  'packages.microsoft.com'
  'azure.archive.ubuntu.com'
  'archive.ubuntu.com'
  'security.ubuntu.com'
]

@description('Defender for Cloud plans to turn on at the Standard tier.')
param defenderPlans array = [
  'VirtualMachines'
  'StorageAccounts'
  'KeyVaults'
  'Arm'
]

@description('Log Analytics retention in days.')
@minValue(30)
@maxValue(730)
param logRetentionDays int = 90

@description('Tags applied to the resource group and every resource in the module.')
param tags object = {
  customer: 'contoso'
  environment: 'prod'
  owner: 'platform@contoso.example'
  cost_centre: 'CC-1001'
  application: 'landing-zone'
}

resource rg 'Microsoft.Resources/resourceGroups@2022-09-01' = {
  name: 'rg-${prefix}-platform'
  location: location
  tags: tags
}

module platform 'modules/platform.bicep' = {
  name: 'platform'
  scope: rg
  params: {
    location: location
    prefix: prefix
    deployFirewall: deployFirewall
    allowedEgressFqdns: allowedEgressFqdns
    logRetentionDays: logRetentionDays
    tags: tags
  }
}

@batchSize(1)
resource defender 'Microsoft.Security/pricings@2023-01-01' = [for plan in defenderPlans: {
  name: plan
  properties: {
    pricingTier: 'Standard'
  }
}]

// Send the subscription activity log to the central workspace.
resource activityLog 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'activity-to-law'
  properties: {
    workspaceId: platform.outputs.workspaceId
    logs: [
      { category: 'Administrative', enabled: true }
      { category: 'Security', enabled: true }
      { category: 'Policy', enabled: true }
      { category: 'Alert', enabled: true }
    ]
  }
}

output resourceGroupName string = rg.name
output workspaceId string = platform.outputs.workspaceId
output keyVaultName string = platform.outputs.keyVaultName
