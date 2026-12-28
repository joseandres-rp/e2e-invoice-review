// Shared by several projects. A person deploys it by hand; no project's pipeline changes it.
targetScope = 'resourceGroup'

@description('Region for all resources. Every app in the environment must use the same region.')
param location string = resourceGroup().location

@description('Name of the shared Container Apps environment.')
@minLength(2)
@maxLength(32)
param containerAppsEnvironmentName string

@description('Name of the Log Analytics workspace that keeps the logs of every app.')
@minLength(4)
@maxLength(63)
param logAnalyticsWorkspaceName string

@description('Object IDs of the pipeline identities that may add apps to the environment. Pass them when deploying; never commit them.')
param appDeployerObjectIds string[] = []

module logAnalytics 'modules/log-analytics.bicep' = {
  name: '${deployment().name}-log-analytics'
  params: {
    location: location
    name: logAnalyticsWorkspaceName
  }
}

module containerAppsEnvironment 'modules/container-apps-environment.bicep' = {
  name: '${deployment().name}-container-apps-environment'
  params: {
    location: location
    name: containerAppsEnvironmentName
    logAnalyticsWorkspaceName: logAnalytics.outputs.name
    appDeployerObjectIds: appDeployerObjectIds
  }
}

@description('Domain of the environment. An app is reached at <app name>.<domain>.')
output containerAppsDomain string = containerAppsEnvironment.outputs.defaultDomain
