// Resource group scoped resources for the platform subscription.
targetScope = 'resourceGroup'

param location string
param prefix string
param deployFirewall bool
param allowedEgressFqdns array
param logRetentionDays int
param tags object

@description('Hub address space.')
param hubAddressSpace string = '10.0.0.0/22'
@description('Spoke address space.')
param spokeAddressSpace string = '10.1.0.0/22'
@description('Private IP that Azure Firewall takes. It is the fourth address of AzureFirewallSubnet.')
param firewallPrivateIp string = '10.0.0.4'

var hubName = 'vnet-${prefix}-hub'
var spokeName = 'vnet-${prefix}-spoke-corp'
var kvName = take('kv-${prefix}-${uniqueString(resourceGroup().id)}', 24)
var routeTableId = resourceId('Microsoft.Network/routeTables', 'rt-${prefix}-spoke')

// Central logging
resource law 'Microsoft.OperationalInsights/workspaces@2022-10-01' = {
  name: 'log-${prefix}-platform'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: logRetentionDays
  }
}

// Network security group used by every spoke subnet
resource nsg 'Microsoft.Network/networkSecurityGroups@2023-05-01' = {
  name: 'nsg-${prefix}-spoke'
  location: location
  tags: tags
  properties: {
    securityRules: [
      {
        name: 'deny-remote-admin-from-internet'
        properties: {
          priority: 100
          direction: 'Inbound'
          access: 'Deny'
          protocol: '*'
          sourceAddressPrefix: 'Internet'
          sourcePortRange: '*'
          destinationAddressPrefix: '*'
          destinationPortRanges: [
            '22'
            '3389'
          ]
        }
      }
    ]
  }
}

resource rt 'Microsoft.Network/routeTables@2023-05-01' = if (deployFirewall) {
  name: 'rt-${prefix}-spoke'
  location: location
  tags: tags
  properties: {
    disableBgpRoutePropagation: true
    routes: [
      {
        name: 'default-to-firewall'
        properties: {
          addressPrefix: '0.0.0.0/0'
          nextHopType: 'VirtualAppliance'
          nextHopIpAddress: firewallPrivateIp
        }
      }
    ]
  }
}

resource hub 'Microsoft.Network/virtualNetworks@2023-05-01' = {
  name: hubName
  location: location
  tags: tags
  properties: {
    addressSpace: { addressPrefixes: [hubAddressSpace] }
    subnets: [
      {
        name: 'AzureFirewallSubnet'
        properties: { addressPrefix: cidrSubnet(hubAddressSpace, 26, 0) }
      }
      {
        name: 'GatewaySubnet'
        properties: { addressPrefix: cidrSubnet(hubAddressSpace, 27, 2) }
      }
      {
        name: 'snet-mgmt'
        properties: {
          addressPrefix: cidrSubnet(hubAddressSpace, 26, 2)
          networkSecurityGroup: { id: nsg.id }
        }
      }
    ]
  }
}

resource spoke 'Microsoft.Network/virtualNetworks@2023-05-01' = {
  name: spokeName
  location: location
  tags: tags
  properties: {
    addressSpace: { addressPrefixes: [spokeAddressSpace] }
    subnets: [
      {
        name: 'snet-app'
        properties: {
          addressPrefix: cidrSubnet(spokeAddressSpace, 24, 0)
          networkSecurityGroup: { id: nsg.id }
          routeTable: deployFirewall ? { id: routeTableId } : null
        }
      }
      {
        name: 'snet-data'
        properties: {
          addressPrefix: cidrSubnet(spokeAddressSpace, 24, 1)
          networkSecurityGroup: { id: nsg.id }
          routeTable: deployFirewall ? { id: routeTableId } : null
        }
      }
      {
        name: 'snet-pe'
        properties: {
          addressPrefix: cidrSubnet(spokeAddressSpace, 26, 8)
          networkSecurityGroup: { id: nsg.id }
        }
      }
    ]
  }
  dependsOn: [
    rt
  ]
}

resource hubToSpoke 'Microsoft.Network/virtualNetworks/virtualNetworkPeerings@2023-05-01' = {
  parent: hub
  name: 'hub-to-spoke-corp'
  properties: {
    remoteVirtualNetwork: { id: spoke.id }
    allowVirtualNetworkAccess: true
    allowForwardedTraffic: true
    allowGatewayTransit: true
    useRemoteGateways: false
  }
}

resource spokeToHub 'Microsoft.Network/virtualNetworks/virtualNetworkPeerings@2023-05-01' = {
  parent: spoke
  name: 'spoke-corp-to-hub'
  properties: {
    remoteVirtualNetwork: { id: hub.id }
    allowVirtualNetworkAccess: true
    allowForwardedTraffic: true
    allowGatewayTransit: false
    useRemoteGateways: false
  }
}

// Optional hub firewall
resource fwPip 'Microsoft.Network/publicIPAddresses@2023-05-01' = if (deployFirewall) {
  name: 'pip-${prefix}-fw'
  location: location
  tags: tags
  sku: { name: 'Standard' }
  properties: { publicIPAllocationMethod: 'Static' }
}

resource fwPolicy 'Microsoft.Network/firewallPolicies@2023-05-01' = if (deployFirewall) {
  name: 'fwp-${prefix}-hub'
  location: location
  tags: tags
  properties: {
    sku: { tier: 'Standard' }
    threatIntelMode: 'Deny'
  }
}

var webProtocols = [
  { protocolType: 'Http', port: 80 }
  { protocolType: 'Https', port: 443 }
]
var windowsUpdateRule = {
  ruleType: 'ApplicationRule'
  name: 'windows-update'
  sourceAddresses: [ spokeAddressSpace ]
  fqdnTags: [ 'WindowsUpdate' ]
  protocols: webProtocols
}
var allowedHostsRule = {
  ruleType: 'ApplicationRule'
  name: 'allowed-hosts'
  sourceAddresses: [ spokeAddressSpace ]
  targetFqdns: allowedEgressFqdns
  protocols: webProtocols
}

// The firewall blocks everything that no rule allows. Without these rules the default route
// would cut every spoke server off from updates, sign-in and monitoring.
resource fwRules 'Microsoft.Network/firewallPolicies/ruleCollectionGroups@2023-05-01' = if (deployFirewall) {
  parent: fwPolicy
  name: 'rcg-spoke-egress'
  properties: {
    priority: 500
    ruleCollections: [
      {
        ruleCollectionType: 'FirewallPolicyFilterRuleCollection'
        name: 'azure-platform'
        priority: 100
        action: { type: 'Allow' }
        rules: [
          {
            ruleType: 'NetworkRule'
            name: 'azure-services'
            ipProtocols: [ 'TCP' ]
            sourceAddresses: [ spokeAddressSpace ]
            destinationAddresses: [ 'AzureActiveDirectory', 'AzureMonitor', 'AzureResourceManager' ]
            destinationPorts: [ '443' ]
          }
        ]
      }
      {
        ruleCollectionType: 'FirewallPolicyFilterRuleCollection'
        name: 'updates'
        priority: 200
        action: { type: 'Allow' }
        rules: empty(allowedEgressFqdns) ? [ windowsUpdateRule ] : [ windowsUpdateRule, allowedHostsRule ]
      }
    ]
  }
}

resource fw 'Microsoft.Network/azureFirewalls@2023-05-01' = if (deployFirewall) {
  name: 'fw-${prefix}-hub'
  location: location
  tags: tags
  properties: {
    sku: {
      name: 'AZFW_VNet'
      tier: 'Standard'
    }
    firewallPolicy: { id: fwPolicy.id }
    ipConfigurations: [
      {
        name: 'ipconfig'
        properties: {
          subnet: { id: '${hub.id}/subnets/AzureFirewallSubnet' }
          publicIPAddress: { id: fwPip.id }
        }
      }
    ]
  }
  dependsOn: [ fwRules ]
}

// Blocked requests show up here, which is how the allow list is maintained.
resource fwDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = if (deployFirewall) {
  name: 'fw-to-law'
  scope: fw
  properties: {
    workspaceId: law.id
    logs: [
      {
        categoryGroup: 'allLogs'
        enabled: true
      }
    ]
  }
}

// Key Vault, reachable only through a private endpoint
resource kv 'Microsoft.KeyVault/vaults@2023-02-01' = {
  name: kvName
  location: location
  tags: tags
  properties: {
    tenantId: tenant().tenantId
    sku: {
      family: 'A'
      name: 'standard'
    }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enablePurgeProtection: true
    publicNetworkAccess: 'Disabled'
    networkAcls: {
      defaultAction: 'Deny'
      bypass: 'AzureServices'
    }
  }
}

resource kvDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'kv-to-law'
  scope: kv
  properties: {
    workspaceId: law.id
    logs: [
      {
        categoryGroup: 'audit'
        enabled: true
      }
    ]
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}

resource dnsZone 'Microsoft.Network/privateDnsZones@2020-06-01' = {
  name: 'privatelink.vaultcore.azure.net'
  location: 'global'
  tags: tags
}

resource dnsLinkHub 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = {
  parent: dnsZone
  name: 'link-hub'
  location: 'global'
  properties: {
    registrationEnabled: false
    virtualNetwork: { id: hub.id }
  }
}

resource dnsLinkSpoke 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = {
  parent: dnsZone
  name: 'link-spoke'
  location: 'global'
  properties: {
    registrationEnabled: false
    virtualNetwork: { id: spoke.id }
  }
}

resource kvPe 'Microsoft.Network/privateEndpoints@2023-05-01' = {
  name: 'pe-${prefix}-kv'
  location: location
  tags: tags
  properties: {
    subnet: { id: '${spoke.id}/subnets/snet-pe' }
    privateLinkServiceConnections: [
      {
        name: 'kv'
        properties: {
          privateLinkServiceId: kv.id
          groupIds: ['vault']
        }
      }
    ]
  }
}

resource kvPeDns 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2023-05-01' = {
  parent: kvPe
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'vault'
        properties: { privateDnsZoneId: dnsZone.id }
      }
    ]
  }
}

output workspaceId string = law.id
output keyVaultName string = kv.name
output hubVnetId string = hub.id
output spokeVnetId string = spoke.id
