// Azure hub for a multi-cloud hybrid network: hub VNet, ExpressRoute gateway,
// ExpressRoute circuit, private peering and diagnostics to Log Analytics.
// All values are placeholders. Not compiled in the environment that built it.
targetScope = 'resourceGroup'

@description('Azure region for the hub.')
param location string = resourceGroup().location

@description('Short name prefix, for example contoso-hub.')
param prefix string = 'contoso-hub'

@description('Hub VNet address space. Must not overlap AWS, Google Cloud or on-premises.')
param hubAddressPrefix string = '10.10.0.0/20'

@description('GatewaySubnet prefix. /27 or larger.')
param gatewaySubnetPrefix string = '10.10.0.0/27'

@description('Azure Firewall subnet prefix. Must be /26 or larger.')
param firewallSubnetPrefix string = '10.10.1.0/26'

@description('Service provider name from the ExpressRoute provider list.')
param serviceProviderName string = 'Example Provider'

@description('Peering location from the ExpressRoute provider list.')
param peeringLocation string = 'Example Location'

@description('Circuit bandwidth in Mbps.')
param bandwidthInMbps int = 1000

@description('BGP ASN used by the customer or provider router on the circuit.')
param peerAsn int = 65010

@description('Primary and secondary /30 link ranges for private peering.')
param primaryPeerPrefix string = '198.51.100.0/30'
param secondaryPeerPrefix string = '198.51.100.4/30'

@description('VLAN ID for private peering.')
param vlanId int = 100

@description('BGP MD5 key for private peering, up to 25 letters and digits. Must match the AZURE neighbor password on the router. Leave empty for no MD5, then remove the password line on the router too.')
@secure()
param peeringSharedKey string = ''

@description('Create the gateway connection. Set true only after the provider shows the circuit as Provisioned.')
param deployConnection bool = false

@description('Resource ID of the Log Analytics workspace that receives diagnostics.')
param logAnalyticsWorkspaceId string = '/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-logging/providers/Microsoft.OperationalInsights/workspaces/law-contoso'

resource hubVnet 'Microsoft.Network/virtualNetworks@2023-09-01' = {
  name: '${prefix}-vnet'
  location: location
  properties: {
    addressSpace: {
      addressPrefixes: [hubAddressPrefix]
    }
    subnets: [
      {
        name: 'GatewaySubnet'
        properties: {
          addressPrefix: gatewaySubnetPrefix
        }
      }
      {
        name: 'AzureFirewallSubnet'
        properties: {
          addressPrefix: firewallSubnetPrefix
        }
      }
    ]
  }
}

resource gatewayPip 'Microsoft.Network/publicIPAddresses@2023-09-01' = {
  name: '${prefix}-ergw-pip'
  location: location
  sku: {
    name: 'Standard'
    tier: 'Regional'
  }
  zones: ['1', '2', '3']
  properties: {
    publicIPAllocationMethod: 'Static'
  }
}

resource erGateway 'Microsoft.Network/virtualNetworkGateways@2023-09-01' = {
  name: '${prefix}-ergw'
  location: location
  properties: {
    gatewayType: 'ExpressRoute'
    sku: {
      name: 'ErGw1AZ'
      tier: 'ErGw1AZ'
    }
    ipConfigurations: [
      {
        name: 'default'
        properties: {
          publicIPAddress: {
            id: gatewayPip.id
          }
          subnet: {
            id: '${hubVnet.id}/subnets/GatewaySubnet'
          }
        }
      }
    ]
  }
}

resource circuit 'Microsoft.Network/expressRouteCircuits@2023-09-01' = {
  name: '${prefix}-er'
  location: location
  sku: {
    name: 'Standard_MeteredData'
    tier: 'Standard'
    family: 'MeteredData'
  }
  properties: {
    serviceProviderProperties: {
      serviceProviderName: serviceProviderName
      peeringLocation: peeringLocation
      bandwidthInMbps: bandwidthInMbps
    }
    allowClassicOperations: false
  }
}

// Private peering is configured here only for circuits where you set it up yourself.
// Many providers configure it for you. Remove this resource in that case.
resource privatePeering 'Microsoft.Network/expressRouteCircuits/peerings@2023-09-01' = {
  parent: circuit
  name: 'AzurePrivatePeering'
  properties: {
    peeringType: 'AzurePrivatePeering'
    peerASN: peerAsn
    primaryPeerAddressPrefix: primaryPeerPrefix
    secondaryPeerAddressPrefix: secondaryPeerPrefix
    vlanId: vlanId
    sharedKey: empty(peeringSharedKey) ? null : peeringSharedKey
  }
}

resource erConnection 'Microsoft.Network/connections@2023-09-01' = if (deployConnection) {
  name: '${prefix}-er-conn'
  location: location
  properties: {
    connectionType: 'ExpressRoute'
    virtualNetworkGateway1: {
      id: erGateway.id
      properties: {}
    }
    peer: {
      id: circuit.id
    }
    routingWeight: 10
  }
  dependsOn: [privatePeering]
}

resource circuitDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'send-to-law'
  scope: circuit
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    metrics: [
      {
        category: 'AllMetrics'
        enabled: true
      }
    ]
  }
}

resource gatewayDiag 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'send-to-law'
  scope: erGateway
  properties: {
    workspaceId: logAnalyticsWorkspaceId
    logs: [
      {
        categoryGroup: 'allLogs'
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

// The service key is a secret, so it is not an output: outputs stay readable in the deployment history.
// Read it with: az network express-route show -g <group> -n <circuit> --query serviceKey -o tsv
output circuitName string = circuit.name
output hubVnetId string = hubVnet.id
output gatewayId string = erGateway.id
