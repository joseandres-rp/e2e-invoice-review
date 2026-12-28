// Container Apps environment: the shared place where the projects' apps run.

@description('Region of the environment and of every app in it.')
param location string

@description('Name of the environment.')
@minLength(2)
@maxLength(32)
param name string

@description('Name of the Log Analytics workspace that keeps the logs of every app.')
@minLength(4)
@maxLength(63)
param logAnalyticsWorkspaceName string

@description('Object IDs of the pipeline identities that may add apps to the environment.')
param appDeployerObjectIds string[]

resource environment 'Microsoft.App/managedEnvironments@2026-07-01' = {
  name: name
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    // Only the Consumption profile: apps that sleep cost nothing, and there is no fixed charge.
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
    // Diagnostic settings choose where logs go. The other option needs a workspace key.
    appLogsConfiguration: {
      destination: 'azure-monitor'
    }
  }
}

resource workspace 'Microsoft.OperationalInsights/workspaces@2026-03-01' existing = {
  name: logAnalyticsWorkspaceName
}

// Logs can only be collected here, for all apps together. An app itself only offers metrics.
// Preview version: the only stable one is from 2016 and allows a single setting with a fixed name.
#disable-next-line use-recent-api-versions
resource logs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: environment
  name: 'app-logs'
  properties: {
    workspaceId: workspace.id
    logs: [
      {
        category: 'ContainerAppConsoleLogs'
        enabled: true
      }
      {
        category: 'ContainerAppSystemLogs'
        enabled: true
      }
    ]
  }
}

// Lets a pipeline read the environment and add apps to it, but not change it.
resource containerAppsOperator 'Microsoft.Authorization/roleDefinitions@2022-04-01' existing = {
  scope: subscription()
  name: 'f3bd1b5c-91fa-40e7-afe7-0c11d331232c'
}

resource appDeployers 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for objectId in appDeployerObjectIds: {
    scope: environment
    name: guid(environment.id, objectId, containerAppsOperator.id)
    properties: {
      principalId: objectId
      principalType: 'ServicePrincipal'
      roleDefinitionId: containerAppsOperator.id
    }
  }
]

@description('Domain of the environment. An app is reached at <app name>.<domain>.')
output defaultDomain string = environment.properties.defaultDomain
