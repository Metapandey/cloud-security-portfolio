// Microsoft Sentinel scheduled analytics rules for the four identity detections, plus the three
// watchlists they read. Rules are built from config/detection-standard.json and queries/*.kql, so
// the standard stays the single source of truth. Placeholder names and data only.
// Not compiled here: the Bicep CLI was not available when this was written. Run
// `az bicep build --file infra/identity-detections.bicep` before you deploy.
targetScope = 'resourceGroup'

@description('Name of the Log Analytics workspace that already has Microsoft Sentinel enabled.')
param workspaceName string

@description('Create the rules enabled. Set false to read them in the portal before they raise incidents.')
param enabled bool = true

@description('Create the three watchlists from watchlists/*.csv. They hold placeholders. Set false if you manage the lists yourself.')
param deployWatchlists bool = true

var standard = loadJsonContent('../config/detection-standard.json')

var queries = {
  'ID-01': loadTextContent('../queries/ID-01-password-spray.kql')
  'ID-02': loadTextContent('../queries/ID-02-oauth-consent.kql')
  'ID-03': loadTextContent('../queries/ID-03-privilege-escalation.kql')
  'ID-04': loadTextContent('../queries/ID-04-account-compromise.kql')
}

var lists = [
  {
    alias: 'BreakGlassAccounts'
    key: 'UserPrincipalName'
    raw: loadTextContent('../watchlists/break-glass-accounts.csv')
  }
  {
    alias: 'PrivilegedAccounts'
    key: 'UserPrincipalName'
    raw: loadTextContent('../watchlists/privileged-accounts.csv')
  }
  {
    alias: 'ApprovedApps'
    key: 'AppId'
    raw: loadTextContent('../watchlists/approved-apps.csv')
  }
]

resource workspace 'Microsoft.OperationalInsights/workspaces@2022-10-01' existing = {
  name: workspaceName
}

resource watchlists 'Microsoft.SecurityInsights/watchlists@2023-02-01' = [for list in lists: if (deployWatchlists) {
  scope: workspace
  name: list.alias
  properties: {
    displayName: list.alias
    watchlistAlias: list.alias
    provider: 'Custom'
    source: 'Local file'
    contentType: 'text/csv'
    itemsSearchKey: list.key
    numberOfLinesToSkip: 0
    rawContent: list.raw
  }
}]

// Rule severity is read from the AlertSeverity column of each query, and the Escalate column is
// kept as a custom detail so the on-call rota can page on it.
resource rules 'Microsoft.SecurityInsights/alertRules@2025-10-01-preview' = [for det in standard.detections: {
  scope: workspace
  name: guid(workspace.id, det.id)
  kind: 'Scheduled'
  dependsOn: [
    watchlists
  ]
  properties: {
    displayName: '${det.id} ${det.name}'
    description: det.description
    severity: 'High'
    enabled: enabled
    query: queries[det.id]
    queryFrequency: det.frequency
    queryPeriod: det.period
    triggerOperator: 'GreaterThan'
    triggerThreshold: 0
    suppressionEnabled: false
    suppressionDuration: 'PT1H'
    tactics: det.tactics
    // Sentinel takes parent techniques (T1110) and sub-techniques (T1110.003) in two separate lists.
    techniques: union(map(det.techniques, t => split(t, '.')[0]), [])
    subTechniques: filter(det.techniques, t => contains(t, '.'))
    entityMappings: det.entities
    alertDetailsOverride: {
      alertSeverityColumnName: 'AlertSeverity'
    }
    customDetails: {
      Escalate: 'Escalate'
    }
    incidentConfiguration: {
      createIncident: true
      groupingConfiguration: {
        enabled: true
        reopenClosedIncident: false
        lookbackDuration: 'P1D'
        matchingMethod: 'AllEntities'
      }
    }
    eventGroupingSettings: {
      aggregationKind: 'SingleAlert'
    }
  }
}]

output ruleNames array = [for (det, i) in standard.detections: '${det.id} ${det.name}']
