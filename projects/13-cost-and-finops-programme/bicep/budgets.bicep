// Monthly subscription budget with actual and forecast alerts.
// Deploy:  az deployment sub create -l westeurope -f bicep/budgets.bicep -p amount=5000 contactEmails='["finops@contoso.example"]'
// Not compiled in the build environment. Run `az bicep build -f bicep/budgets.bicep` first.
targetScope = 'subscription'

@description('Budget name.')
param budgetName string = 'budget-monthly'

@description('Monthly amount in the billing currency.')
param amount int

@description('First day of the month the budget starts, for example 2026-12-01T00:00:00Z. Must be the first of a month.')
param startDate string = '2026-12-01T00:00:00Z'

@description('Who is told. Use a shared mailbox, not a person.')
param contactEmails array

@description('Alert when actual spend passes these percentages of the budget.')
param actualThresholds array = [
  50
  80
  100
]

@description('Alert when forecast spend passes these percentages of the budget.')
param forecastThresholds array = [
  100
  110
]

var actualNotifications = [for t in actualThresholds: {
  key: 'actual-${t}'
  value: {
    enabled: true
    operator: 'GreaterThan'
    threshold: t
    thresholdType: 'Actual'
    contactEmails: contactEmails
  }
}]

var forecastNotifications = [for t in forecastThresholds: {
  key: 'forecast-${t}'
  value: {
    enabled: true
    operator: 'GreaterThan'
    threshold: t
    thresholdType: 'Forecasted'
    contactEmails: contactEmails
  }
}]

resource budget 'Microsoft.Consumption/budgets@2023-05-01' = {
  name: budgetName
  properties: {
    category: 'Cost'
    amount: amount
    timeGrain: 'Monthly'
    timePeriod: {
      startDate: startDate
    }
    notifications: toObject(concat(actualNotifications, forecastNotifications), item => item.key, item => item.value)
  }
}

output budgetId string = budget.id
