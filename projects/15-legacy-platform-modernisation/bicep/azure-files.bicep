// Storage account and one file share for a file server move. Generic reference, placeholders only.
// Not compiled in the environment that wrote it: run `az bicep build -f azure-files.bicep` first.
targetScope = 'resourceGroup'

param location string = resourceGroup().location
param storageAccountName string = 'stcontosofiles001'
param shareName string = 'finance'

@description('Share quota in GiB. Take it from scripts/fileshare_check.py output.')
param shareQuotaGiB int = 832

@allowed(['Hot', 'Cool', 'TransactionOptimized'])
param shareTier string = 'Hot'

@description('Subnet for the private endpoint. Leave empty for a lab: the account then stays on its public endpoint, which is not a production setting.')
param privateEndpointSubnetId string = ''

@description('Resource ID of the privatelink.file.core.windows.net zone. Needed with a private endpoint.')
param filePrivateDnsZoneId string = ''

param logAnalyticsWorkspaceId string = '/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-monitor/providers/Microsoft.OperationalInsights/workspaces/law-contoso'

@description('Kerberos only is the production setting. Set false only for a lab or for a first copy over SMB with the storage key (NTLMv2).')
param kerberosOnly bool = true

var usePrivateEndpoint = !empty(privateEndpointSubnetId)

resource storage 'Microsoft.Storage/storageAccounts@2023-01-01' = {
  name: storageAccountName
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_ZRS' }
  properties: {
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    allowBlobPublicAccess: false
    allowSharedKeyAccess: true // needed for the first copy with a key, switch off after identity based access works
    publicNetworkAccess: usePrivateEndpoint ? 'Disabled' : 'Enabled'
    networkAcls: { defaultAction: usePrivateEndpoint ? 'Deny' : 'Allow', bypass: 'AzureServices' }
  }
}

resource fileService 'Microsoft.Storage/storageAccounts/fileServices@2023-01-01' = {
  parent: storage
  name: 'default'
  properties: {
    shareDeleteRetentionPolicy: { enabled: true, days: 14 }
    protocolSettings: { smb: { versions: 'SMB3.0;SMB3.1.1', authenticationMethods: kerberosOnly ? 'Kerberos' : 'NTLMv2;Kerberos', channelEncryption: 'AES-128-GCM;AES-256-GCM' } }
  }
}

resource share 'Microsoft.Storage/storageAccounts/fileServices/shares@2023-01-01' = {
  parent: fileService
  name: shareName
  properties: {
    shareQuota: shareQuotaGiB
    accessTier: shareTier
    enabledProtocols: 'SMB'
  }
}

resource pe 'Microsoft.Network/privateEndpoints@2023-09-01' = if (usePrivateEndpoint) {
  name: '${storageAccountName}-file-pe'
  location: location
  properties: {
    subnet: { id: privateEndpointSubnetId }
    privateLinkServiceConnections: [
      {
        name: 'file'
        properties: { privateLinkServiceId: storage.id, groupIds: ['file'] }
      }
    ]
  }
}

resource peDns 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-09-01' = if (usePrivateEndpoint && !empty(filePrivateDnsZoneId)) {
  parent: pe
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      { name: 'file', properties: { privateDnsZoneId: filePrivateDnsZoneId } }
    ]
  }
}

resource diag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'files-to-law'
  scope: fileService
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      { category: 'StorageRead', enabled: true }
      { category: 'StorageWrite', enabled: true }
      { category: 'StorageDelete', enabled: true }
    ]
    metrics: [
      { category: 'Transaction', enabled: true }
    ]
  }
}

output shareUnc string = '\\\\${storageAccountName}.file.${environment().suffixes.storage}\\${shareName}'
