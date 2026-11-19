// Management group hierarchy for a landing zone.
// Scope: tenant. Deploy with: az deployment tenant create
targetScope = 'tenant'

@description('Short prefix used in management group IDs. Use lower case letters and digits.')
param prefix string = 'contoso'

@description('Display name for the top management group.')
param rootDisplayName string = 'Contoso'

resource root 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: prefix
  properties: {
    displayName: rootDisplayName
  }
}

resource platform 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: '${prefix}-platform'
  properties: {
    displayName: 'Platform'
    details: { parent: { id: root.id } }
  }
}

resource identity 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: '${prefix}-identity'
  properties: {
    displayName: 'Identity'
    details: { parent: { id: platform.id } }
  }
}

resource management 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: '${prefix}-management'
  properties: {
    displayName: 'Management'
    details: { parent: { id: platform.id } }
  }
}

resource connectivity 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: '${prefix}-connectivity'
  properties: {
    displayName: 'Connectivity'
    details: { parent: { id: platform.id } }
  }
}

resource landingZones 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: '${prefix}-landingzones'
  properties: {
    displayName: 'Landing Zones'
    details: { parent: { id: root.id } }
  }
}

resource corp 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: '${prefix}-corp'
  properties: {
    displayName: 'Corp'
    details: { parent: { id: landingZones.id } }
  }
}

resource online 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: '${prefix}-online'
  properties: {
    displayName: 'Online'
    details: { parent: { id: landingZones.id } }
  }
}

resource sandbox 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: '${prefix}-sandbox'
  properties: {
    displayName: 'Sandbox'
    details: { parent: { id: root.id } }
  }
}

resource decommissioned 'Microsoft.Management/managementGroups@2021-04-01' = {
  name: '${prefix}-decommissioned'
  properties: {
    displayName: 'Decommissioned'
    details: { parent: { id: root.id } }
  }
}

output rootId string = root.id
output landingZonesId string = landingZones.id
output platformId string = platform.id
