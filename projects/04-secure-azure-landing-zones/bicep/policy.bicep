// Policy baseline for a management group.
// Scope: management group. Deploy with: az deployment mg create --management-group-id <id>
// Creates one custom initiative (a security baseline) and assigns it, plus any built-in
// regulatory initiatives you list in regulatoryInitiativeIds.
targetScope = 'managementGroup'

@description('Regions that resources may be created in.')
param allowedLocations array = [
  'westeurope'
  'northeurope'
]

@description('Tag every resource must carry.')
param requiredTagName string = 'cost_centre'

@description('Default = enforce (deny effects block), DoNotEnforce = report only. Start with DoNotEnforce.')
@allowed([
  'Default'
  'DoNotEnforce'
])
param enforcementMode string = 'DoNotEnforce'

@description('Full resource IDs of built-in regulatory initiatives to assign for compliance reporting (ISO 27001, HIPAA, SOC 2, GDPR related and so on). Look them up with: az policy set-definition list --query "[?policyType==\'BuiltIn\'].{n:displayName,id:id}"')
param regulatoryInitiativeIds array = []

var builtIn = {
  allowedLocations: 'e56962a6-4747-49cd-b67b-bf8b01975c4c'
  requireTag: '871b6d14-10aa-478d-b590-94f262ecfa99'
  secureTransfer: '404c3081-a854-4457-ae30-26a93ef643f9'
  storageNetwork: '34c877ad-507e-4c82-993e-3452a6e0ad3c'
  nicPublicIp: '83a86a26-fd1f-447c-b59d-e51f44264114'
  subnetNsg: 'e71308d3-144b-4262-b144-efdc3cc90517'
}

resource baseline 'Microsoft.Authorization/policySetDefinitions@2021-06-01' = {
  name: 'lz-security-baseline'
  properties: {
    displayName: 'Landing zone security baseline'
    description: 'Location, tagging, encryption in transit and network exposure checks applied to every landing zone.'
    policyType: 'Custom'
    metadata: {
      category: 'Security'
      version: '1.0.0'
    }
    parameters: {
      allowedLocations: {
        type: 'Array'
        metadata: { displayName: 'Allowed locations' }
      }
      requiredTagName: {
        type: 'String'
        metadata: { displayName: 'Required tag name' }
      }
    }
    policyDefinitions: [
      {
        policyDefinitionReferenceId: 'allowed-locations'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.allowedLocations)
        parameters: {
          listOfAllowedLocations: { value: '[parameters(\'allowedLocations\')]' }
        }
      }
      {
        policyDefinitionReferenceId: 'require-tag'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.requireTag)
        parameters: {
          tagName: { value: '[parameters(\'requiredTagName\')]' }
        }
      }
      {
        policyDefinitionReferenceId: 'storage-secure-transfer'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.secureTransfer)
      }
      {
        policyDefinitionReferenceId: 'storage-restrict-network'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.storageNetwork)
      }
      {
        policyDefinitionReferenceId: 'nic-no-public-ip'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.nicPublicIp)
      }
      {
        policyDefinitionReferenceId: 'subnet-requires-nsg'
        policyDefinitionId: tenantResourceId('Microsoft.Authorization/policyDefinitions', builtIn.subnetNsg)
      }
    ]
  }
}

resource baselineAssignment 'Microsoft.Authorization/policyAssignments@2022-06-01' = {
  name: 'lz-baseline'
  properties: {
    displayName: 'Landing zone security baseline'
    policyDefinitionId: baseline.id
    enforcementMode: enforcementMode
    parameters: {
      allowedLocations: { value: allowedLocations }
      requiredTagName: { value: requiredTagName }
    }
  }
}

// Built-in regulatory initiatives are assigned for reporting only. They do not need an identity
// because they audit and do not remediate.
resource regulatory 'Microsoft.Authorization/policyAssignments@2022-06-01' = [for (id, i) in regulatoryInitiativeIds: {
  name: 'reg-${i}'
  properties: {
    displayName: 'Regulatory initiative ${i}'
    policyDefinitionId: id
    enforcementMode: 'DoNotEnforce'
  }
}]

output baselineInitiativeId string = baseline.id
output baselineAssignmentId string = baselineAssignment.id
