// Pooled AVD host pool, desktop app group, workspace, scaling plan and an Azure Files share for FSLogix.
// Generic reference. Names and IDs are placeholders. Not compiled in the environment that wrote it.
// Session hosts are created from your image pipeline and joined to the pool with a registration token.
targetScope = 'resourceGroup'

param location string = resourceGroup().location
param prefix string = 'contoso-avd'

@description('Maximum sessions per session host. Take it from scripts/size-host-pool.py.')
param maxSessionLimit int = 32

@description('Premium file share size in GiB for FSLogix profiles.')
param profileShareGiB int = 1500

@description('Object ID of the Azure Virtual Desktop service principal in your tenant, used for scaling plan power actions.')
param avdServicePrincipalObjectId string = '00000000-0000-0000-0000-000000000000'

param logAnalyticsWorkspaceId string = '/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-monitor/providers/Microsoft.OperationalInsights/workspaces/law-contoso'

@description('Time zone of the working day for the scaling plan.')
param scalingTimeZone string = 'GMT Standard Time'

@description('Subnet for the storage private endpoint. Leave empty for a lab: the share then stays reachable over the public endpoint with Kerberos auth only.')
param privateEndpointSubnetId string = ''

@description('Resource ID of the privatelink.file.core.windows.net DNS zone. Needed with a private endpoint.')
param filePrivateDnsZoneId string = ''

@description('Entra ID group object ID that may use the desktop. It also gets read and write access to the profile share.')
param userGroupObjectId string = '00000000-0000-0000-0000-000000000000'

var hostPoolName = '${prefix}-hp'
var storageName = toLower(replace('${prefix}fsl', '-', ''))
var usePrivateEndpoint = !empty(privateEndpointSubnetId)

resource hostPool 'Microsoft.DesktopVirtualization/hostPools@2023-09-05' = {
  name: hostPoolName
  location: location
  properties: {
    hostPoolType: 'Pooled'
    loadBalancerType: 'DepthFirst'
    preferredAppGroupType: 'Desktop'
    maxSessionLimit: maxSessionLimit
    validationEnvironment: false
    startVMOnConnect: true
    // Entra ID joined hosts with single sign-on, and no clipboard or drive redirection to the local device.
    customRdpProperty: 'targetisaadjoined:i:1;enablerdsaadauth:i:1;drivestoredirect:s:;redirectclipboard:i:0;audiocapturemode:i:1;camerastoredirect:s:*'
  }
}

resource appGroup 'Microsoft.DesktopVirtualization/applicationGroups@2023-09-05' = {
  name: '${prefix}-dag'
  location: location
  properties: {
    applicationGroupType: 'Desktop'
    hostPoolArmPath: hostPool.id
    friendlyName: 'Contoso desktop'
  }
}

resource workspace 'Microsoft.DesktopVirtualization/workspaces@2023-09-05' = {
  name: '${prefix}-ws'
  location: location
  properties: {
    friendlyName: 'Contoso workspace'
    applicationGroupReferences: [ appGroup.id ]
  }
}

// Role: Desktop Virtualization User
resource userAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(appGroup.id, userGroupObjectId, 'dvu')
  scope: appGroup
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '1d18fff3-a72a-46b5-b4a9-0b38a3cd7e63')
    principalId: userGroupObjectId
    principalType: 'Group'
  }
}

// Role: Desktop Virtualization Power On Off Contributor, needed for scaling plan and start on connect
resource powerRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(resourceGroup().id, avdServicePrincipalObjectId, 'power')
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '40c5ff49-9181-41f8-ae61-143b0e78555e')
    principalId: avdServicePrincipalObjectId
    principalType: 'ServicePrincipal'
  }
}

resource scalingPlan 'Microsoft.DesktopVirtualization/scalingPlans@2023-09-05' = {
  name: '${prefix}-sp'
  location: location
  properties: {
    hostPoolType: 'Pooled'
    timeZone: scalingTimeZone
    exclusionTag: 'no-autoscale'
    schedules: [
      {
        name: 'weekdays'
        daysOfWeek: [ 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday' ]
        rampUpStartTime: { hour: 7, minute: 0 }
        rampUpLoadBalancingAlgorithm: 'BreadthFirst'
        rampUpMinimumHostsPct: 25
        rampUpCapacityThresholdPct: 60
        peakStartTime: { hour: 9, minute: 0 }
        peakLoadBalancingAlgorithm: 'DepthFirst'
        rampDownStartTime: { hour: 17, minute: 30 }
        rampDownLoadBalancingAlgorithm: 'DepthFirst'
        rampDownMinimumHostsPct: 10
        rampDownCapacityThresholdPct: 90
        rampDownForceLogoffUsers: false
        rampDownWaitTimeMinutes: 30
        rampDownNotificationMessage: 'This desktop will shut down soon. Save your work and sign out.'
        rampDownStopHostsWhen: 'ZeroSessions'
        offPeakStartTime: { hour: 20, minute: 0 }
        offPeakLoadBalancingAlgorithm: 'DepthFirst'
      }
    ]
    hostPoolReferences: [
      {
        hostPoolArmPath: hostPool.id
        scalingPlanEnabled: true
      }
    ]
  }
  dependsOn: [ powerRole ]
}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  kind: 'FileStorage'
  sku: { name: 'Premium_ZRS' }
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
    publicNetworkAccess: usePrivateEndpoint ? 'Disabled' : 'Enabled'
    azureFilesIdentityBasedAuthentication: {
      directoryServiceOptions: 'AADKERB'
    }
  }
}

resource fileService 'Microsoft.Storage/storageAccounts/fileServices@2023-05-01' = {
  parent: storage
  name: 'default'
  properties: {
    shareDeleteRetentionPolicy: { enabled: true, days: 14 }
  }
}

resource profileShare 'Microsoft.Storage/storageAccounts/fileServices/shares@2023-05-01' = {
  parent: fileService
  name: 'profiles'
  properties: {
    shareQuota: profileShareGiB
    enabledProtocols: 'SMB'
  }
}

// Role: Storage File Data SMB Share Contributor. Without it nobody can open the share, and the
// FSLogix settings then block sign-in. Folder permissions (NTFS) are set once by hand, see the README.
resource profileAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(storage.id, userGroupObjectId, 'smb-contributor')
  scope: storage
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '0c867c2a-1d8c-454a-a3db-ab2ea1bdc8bb')
    principalId: userGroupObjectId
    principalType: 'Group'
  }
}

// Production pattern: session hosts reach the profile share only through this private endpoint.
resource filePe 'Microsoft.Network/privateEndpoints@2023-11-01' = if (usePrivateEndpoint) {
  name: '${storageName}-file-pe'
  location: location
  properties: {
    subnet: { id: privateEndpointSubnetId }
    privateLinkServiceConnections: [
      {
        name: 'file'
        properties: {
          privateLinkServiceId: storage.id
          groupIds: [ 'file' ]
        }
      }
    ]
  }
}

resource filePeDns 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-11-01' = if (usePrivateEndpoint && !empty(filePrivateDnsZoneId)) {
  parent: filePe
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'file'
        properties: { privateDnsZoneId: filePrivateDnsZoneId }
      }
    ]
  }
}

resource hpDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'to-log-analytics'
  scope: hostPool
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      { category: 'Checkpoint', enabled: true }
      { category: 'Error', enabled: true }
      { category: 'Management', enabled: true }
      { category: 'Connection', enabled: true }
      { category: 'HostRegistration', enabled: true }
      { category: 'AgentHealthStatus', enabled: true }
      { category: 'AutoscaleEvaluationPooled', enabled: true }
    ]
  }
}

resource wsDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'to-log-analytics'
  scope: workspace
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      { category: 'Checkpoint', enabled: true }
      { category: 'Error', enabled: true }
      { category: 'Management', enabled: true }
      { category: 'Feed', enabled: true }
    ]
  }
}

output hostPoolId string = hostPool.id
output profileSharePath string = '\\\\${storage.name}.file.${environment().suffixes.storage}\\profiles'
