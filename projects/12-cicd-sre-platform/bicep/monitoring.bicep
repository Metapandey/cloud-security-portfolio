// On-call action groups and the two SLO burn rate alerts.
// Generic reference. Placeholder addresses and IDs. Not compiled in the environment that wrote it.
targetScope = 'resourceGroup'

param location string = resourceGroup().location

@description('Workspace that holds the AppRequests table.')
param logAnalyticsWorkspaceId string = '/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/rg-monitor/providers/Microsoft.OperationalInsights/workspaces/law-contoso'

@description('Webhook of the paging tool (on-call rota). Keep it out of source control and pass it at deploy time.')
@secure()
param pagingWebhookUrl string

param ticketEmail string = 'payments-team@contoso.example'

var fastQuery = loadTextContent('../queries/burn-rate-fast.kql')
var slowQuery = loadTextContent('../queries/burn-rate-slow.kql')

resource pageGroup 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: 'ag-checkout-page'
  location: 'global'
  properties: {
    groupShortName: 'chkpage'
    enabled: true
    webhookReceivers: [
      {
        name: 'oncall-pager'
        serviceUri: pagingWebhookUrl
        useCommonAlertSchema: true
      }
    ]
  }
}

resource ticketGroup 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: 'ag-checkout-ticket'
  location: 'global'
  properties: {
    groupShortName: 'chktkt'
    enabled: true
    emailReceivers: [
      {
        name: 'team-queue'
        emailAddress: ticketEmail
        useCommonAlertSchema: true
      }
    ]
  }
}

resource fastBurn 'Microsoft.Insights/scheduledQueryRules@2023-03-15-preview' = {
  name: 'slo-checkout-availability-fast-burn'
  location: location
  properties: {
    displayName: 'checkout-api availability: fast error budget burn'
    description: 'Burn rate above 14.4 over 1 hour and 5 minutes. Runbook: runbooks/high-error-rate.md'
    severity: 1
    enabled: true
    scopes: [ logAnalyticsWorkspaceId ]
    evaluationFrequency: 'PT5M'
    windowSize: 'PT1H'
    autoMitigate: true
    criteria: {
      allOf: [
        {
          query: fastQuery
          timeAggregation: 'Count'
          operator: 'GreaterThan'
          threshold: 0
          failingPeriods: {
            numberOfEvaluationPeriods: 1
            minFailingPeriodsToAlert: 1
          }
        }
      ]
    }
    actions: {
      actionGroups: [ pageGroup.id ]
    }
  }
}

resource slowBurn 'Microsoft.Insights/scheduledQueryRules@2023-03-15-preview' = {
  name: 'slo-checkout-availability-slow-burn'
  location: location
  properties: {
    displayName: 'checkout-api availability: slow error budget burn'
    description: 'Burn rate above 6 over 6 hours and 30 minutes. Opens a ticket, no page.'
    severity: 3
    enabled: true
    scopes: [ logAnalyticsWorkspaceId ]
    evaluationFrequency: 'PT30M'
    windowSize: 'PT6H'
    autoMitigate: true
    criteria: {
      allOf: [
        {
          query: slowQuery
          timeAggregation: 'Count'
          operator: 'GreaterThan'
          threshold: 0
          failingPeriods: {
            numberOfEvaluationPeriods: 1
            minFailingPeriodsToAlert: 1
          }
        }
      ]
    }
    actions: {
      actionGroups: [ ticketGroup.id ]
    }
  }
}

output pageActionGroupId string = pageGroup.id
