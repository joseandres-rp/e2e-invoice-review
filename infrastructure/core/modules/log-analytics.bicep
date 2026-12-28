// Log Analytics: keeps the logs of every app in the shared environment.

@description('Region of the workspace.')
param location string

@description('Name of the workspace.')
@minLength(4)
@maxLength(63)
param name string

resource workspace 'Microsoft.OperationalInsights/workspaces@2026-03-01' = {
  name: name
  location: location
  properties: {
    sku: {
      name: 'PerGB2018'
    }
    retentionInDays: 30
    // Stops collecting for the rest of the day, so a mistake can't get expensive.
    workspaceCapping: {
      dailyQuotaGb: json('0.1')
    }
    features: {
      // Microsoft Entra sign-in only, no workspace keys.
      disableLocalAuth: true
    }
  }
}

@description('Name of the workspace.')
output name string = workspace.name
