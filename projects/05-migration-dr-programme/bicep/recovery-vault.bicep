// Recovery Services vault for Azure Site Recovery and Azure Backup, with a replication policy
// for Azure to Azure recovery and diagnostics sent to a central workspace.
// Scope: resource group. Deploy into the DR region resource group.
targetScope = 'resourceGroup'

@description('Region of the vault. Use the DR region for the vault that receives replicated machines.')
param location string = resourceGroup().location

@description('Vault name.')
param vaultName string = 'rsv-contoso-dr'

@description('Resource ID of the Log Analytics workspace that receives vault diagnostics.')
param workspaceId string

@description('Recovery point retention in minutes. 1440 = 24 hours.')
param recoveryPointHistoryMinutes int = 1440

@description('Crash-consistent recovery point frequency in minutes.')
param crashConsistentFrequencyMinutes int = 5

@description('App-consistent recovery point frequency in minutes. 0 turns it off.')
param appConsistentFrequencyMinutes int = 60

param tags object = {
  customer: 'contoso'
  environment: 'dev'
  owner: 'platform@contoso.example'
  cost_centre: 'CC-1001'
  application: 'migration-and-dr'
}

resource vault 'Microsoft.RecoveryServices/vaults@2023-04-01' = {
  name: vaultName
  location: location
  tags: tags
  sku: {
    name: 'RS0'
    tier: 'Standard'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    publicNetworkAccess: 'Disabled'
    securitySettings: {
      softDeleteSettings: {
        softDeleteState: 'AlwaysON'
        softDeleteRetentionPeriodInDays: 14
      }
      immutabilitySettings: {
        state: 'Unlocked'
      }
    }
  }
}

// Azure to Azure replication policy. On-premises sources use a different provider and a
// configuration server or appliance, so create those policies from the portal or the provider docs.
resource a2aPolicy 'Microsoft.RecoveryServices/vaults/replicationPolicies@2023-06-01' = {
  parent: vault
  name: 'a2a-24h-5m-60m'
  properties: {
    providerSpecificInput: {
      instanceType: 'A2A'
      recoveryPointHistory: recoveryPointHistoryMinutes
      crashConsistentFrequencyInMinutes: crashConsistentFrequencyMinutes
      appConsistentFrequencyInMinutes: appConsistentFrequencyMinutes
      multiVmSyncStatus: 'Enable'
    }
  }
}

resource diag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'vault-to-law'
  scope: vault
  properties: {
    workspaceId: workspaceId
    logAnalyticsDestinationType: 'Dedicated'
    logs: [
      { category: 'AzureSiteRecoveryJobs', enabled: true }
      { category: 'AzureSiteRecoveryEvents', enabled: true }
      { category: 'AzureSiteRecoveryReplicatedItems', enabled: true }
      { category: 'AzureSiteRecoveryReplicationStats', enabled: true }
      { category: 'AzureSiteRecoveryRecoveryPoints', enabled: true }
    ]
  }
}

output vaultId string = vault.id
output policyId string = a2aPolicy.id
