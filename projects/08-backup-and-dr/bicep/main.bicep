// Recovery Services vault for Azure Backup and Site Recovery, with tiered VM backup policies.
// Generic reference. Names and IDs are placeholders. Not compiled in the environment that wrote it.
targetScope = 'resourceGroup'

@description('Region of the vault. Use the same region as the protected VMs.')
param location string = resourceGroup().location

@description('Vault name.')
param vaultName string = 'rsv-contoso-backup'

@description('Resource ID of the Log Analytics workspace that receives backup and replication logs.')
param logAnalyticsWorkspaceId string = '/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-monitor/providers/Microsoft.OperationalInsights/workspaces/law-contoso'

@allowed([ 'GeoRedundant', 'LocallyRedundant', 'ZoneRedundant' ])
param storageRedundancy string = 'GeoRedundant'

@description('Allow restore in the paired region. Only valid with GeoRedundant storage.')
param enableCrossRegionRestore bool = true

@description('Backup tiers. Keep in step with config/retention-tiers.json. frequencyHours is 24 for a daily policy, or 4, 6, 8 or 12 for an Enhanced (V2) policy that runs around the clock from runTime.')
param tiers array = [
  { name: 'gold', runTime: '2026-01-01T02:00:00Z', frequencyHours: 4, dailyDays: 30, weeklyWeeks: 12, monthlyMonths: 12, instantRestoreDays: 5 }
  { name: 'silver', runTime: '2026-01-01T23:00:00Z', frequencyHours: 24, dailyDays: 14, weeklyWeeks: 8, monthlyMonths: 6, instantRestoreDays: 2 }
  { name: 'bronze', runTime: '2026-01-01T23:30:00Z', frequencyHours: 24, dailyDays: 7, weeklyWeeks: 4, monthlyMonths: 0, instantRestoreDays: 2 }
]

resource vault 'Microsoft.RecoveryServices/vaults@2024-04-01' = {
  name: vaultName
  location: location
  sku: {
    name: 'RS0'
    tier: 'Standard'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    publicNetworkAccess: 'Enabled'
  }
}

// Storage redundancy must be set before the first item is protected.
resource storageConfig 'Microsoft.RecoveryServices/vaults/backupstorageconfig@2023-04-01' = {
  parent: vault
  name: 'vaultstorageconfig'
  properties: {
    storageModelType: storageRedundancy
    crossRegionRestoreFlag: storageRedundancy == 'GeoRedundant' ? enableCrossRegionRestore : false
  }
}

// Soft delete keeps deleted backups recoverable, which limits damage from a stolen admin account.
resource vaultConfig 'Microsoft.RecoveryServices/vaults/backupconfig@2023-04-01' = {
  parent: vault
  name: 'vaultconfig'
  properties: {
    enhancedSecurityState: 'Enabled'
    softDeleteFeatureState: 'Enabled'
  }
}

resource policies 'Microsoft.RecoveryServices/vaults/backupPolicies@2023-04-01' = [for t in tiers: {
  parent: vault
  name: 'vm-${t.name}'
  properties: {
    backupManagementType: 'AzureIaasVM'
    policyType: t.frequencyHours < 24 ? 'V2' : 'V1'
    instantRpRetentionRangeInDays: t.instantRestoreDays
    timeZone: 'UTC'
    schedulePolicy: t.frequencyHours < 24 ? {
      schedulePolicyType: 'SimpleSchedulePolicyV2'
      scheduleRunFrequency: 'Hourly'
      hourlySchedule: {
        interval: t.frequencyHours
        scheduleWindowStartTime: t.runTime
        scheduleWindowDuration: 24
      }
    } : {
      schedulePolicyType: 'SimpleSchedulePolicy'
      scheduleRunFrequency: 'Daily'
      scheduleRunTimes: [ t.runTime ]
    }
    retentionPolicy: {
      retentionPolicyType: 'LongTermRetentionPolicy'
      dailySchedule: {
        retentionTimes: [ t.runTime ]
        retentionDuration: {
          count: t.dailyDays
          durationType: 'Days'
        }
      }
      weeklySchedule: {
        daysOfTheWeek: [ 'Sunday' ]
        retentionTimes: [ t.runTime ]
        retentionDuration: {
          count: t.weeklyWeeks
          durationType: 'Weeks'
        }
      }
      monthlySchedule: t.monthlyMonths > 0 ? {
        retentionScheduleFormatType: 'Weekly'
        retentionScheduleWeekly: {
          daysOfTheWeek: [ 'Sunday' ]
          weeksOfTheMonth: [ 'First' ]
        }
        retentionTimes: [ t.runTime ]
        retentionDuration: {
          count: t.monthlyMonths
          durationType: 'Months'
        }
      } : null
    }
  }
  dependsOn: [ vaultConfig ]
}]

// Resource specific tables: CoreAzureBackup, AddonAzureBackupJobs, ASRJobs, ASRReplicatedItems and others.
resource diag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'to-log-analytics'
  scope: vault
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logAnalyticsDestinationType: 'Dedicated'
    logs: [
      { category: 'CoreAzureBackup', enabled: true }
      { category: 'AddonAzureBackupJobs', enabled: true }
      { category: 'AddonAzureBackupPolicy', enabled: true }
      { category: 'AddonAzureBackupProtectedInstance', enabled: true }
      { category: 'AddonAzureBackupStorage', enabled: true }
      { category: 'AzureSiteRecoveryJobs', enabled: true }
      { category: 'AzureSiteRecoveryReplicatedItems', enabled: true }
      { category: 'AzureSiteRecoveryReplicationStats', enabled: true }
      { category: 'AzureSiteRecoveryRecoveryPoints', enabled: true }
    ]
  }
}

output vaultId string = vault.id
output policyNames array = [for t in tiers: 'vm-${t.name}']
