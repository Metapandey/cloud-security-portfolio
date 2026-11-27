// Require a tag on every resource. One definition, one assignment per required tag.
// The effect starts as Audit so nothing breaks in a lab or on an existing estate.
// Switch to Deny after the backlog from scripts/tag_compliance.py is cleared.
// Not compiled in the build environment. Run `az bicep build -f bicep/tag-policy.bicep` first.
targetScope = 'subscription'

@allowed([
  'Audit'
  'Deny'
  'Disabled'
])
param effect string = 'Audit'

param requiredTags array = [
  'customer'
  'environment'
  'owner'
  'cost_centre'
  'application'
]

resource def 'Microsoft.Authorization/policyDefinitions@2021-06-01' = {
  name: 'finops-require-tag'
  properties: {
    displayName: 'FinOps: require a tag on resources'
    policyType: 'Custom'
    mode: 'Indexed'
    metadata: {
      category: 'Cost Management'
    }
    parameters: {
      tagName: {
        type: 'String'
        metadata: {
          displayName: 'Tag name'
        }
      }
      effect: {
        type: 'String'
        allowedValues: [
          'Audit'
          'Deny'
          'Disabled'
        ]
        defaultValue: 'Audit'
      }
    }
    policyRule: {
      if: {
        field: '[concat(\'tags[\', parameters(\'tagName\'), \']\')]'
        exists: 'false'
      }
      then: {
        effect: '[parameters(\'effect\')]'
      }
    }
  }
}

resource assign 'Microsoft.Authorization/policyAssignments@2022-06-01' = [for t in requiredTags: {
  name: 'finops-tag-${t}'
  properties: {
    displayName: 'FinOps: require tag ${t}'
    policyDefinitionId: def.id
    enforcementMode: 'Default'
    parameters: {
      tagName: {
        value: t
      }
      effect: {
        value: effect
      }
    }
  }
}]
