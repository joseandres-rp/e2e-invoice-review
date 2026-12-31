targetScope = 'resourceGroup'

@description('Region for all resources.')
param location string = resourceGroup().location

@description('Name of the shared SQL server. A person creates it by hand.')
@minLength(1)
@maxLength(63)
param sqlServerName string

@description('Name of the database that stores the reviews. A person creates it by hand on the shared server.')
@minLength(1)
@maxLength(128)
param sqlDatabaseName string

@description('Name of the storage account for the original files. It must be unique across Azure.')
@minLength(3)
@maxLength(24)
param storageAccountName string

@description('Name of the container app that hosts the project.')
@minLength(2)
@maxLength(32)
param containerAppName string

@description('Name of the job that deletes the documents of earlier days every night.')
@minLength(2)
@maxLength(32)
param cleanupJobName string

@description('Name of the shared Container Apps environment.')
@minLength(2)
@maxLength(32)
param containerAppsEnvironmentName string

@description('Resource group of the shared Container Apps environment.')
@minLength(1)
@maxLength(90)
param containerAppsEnvironmentResourceGroupName string

@description('Name of the managed identity the app signs in with. A person creates it by hand.')
@minLength(3)
@maxLength(128)
param appIdentityName string

@description('Name of the Foundry resource that reads documents and runs the model.')
@minLength(2)
@maxLength(64)
param foundryName string

@description('Name of the Foundry project that holds the agents.')
@minLength(2)
@maxLength(64)
param foundryProjectName string

@description('Name of the model deployment in the Foundry resource.')
@minLength(1)
@maxLength(64)
param modelDeploymentName string

@description('Container image to run. The pipeline passes the one that is running. The default is a sample page from Microsoft.')
param containerImage string = 'mcr.microsoft.com/k8se/quickstart:latest'

@description('Port the container listens on. It belongs to the image, so pass both together.')
param containerPort int = 80

@description('Client ID of the Microsoft Entra app that people sign in to. Without it, the container app is not deployed. Pass it when deploying; never commit it.')
param loginClientId string = ''

// Built from the name, so the pipeline needs no role on the shared server. The suffix starts with a dot.
var sqlServerAddress = '${sqlServerName}${az.environment().suffixes.sqlServerHostname}'

// The app and the nightly job run the same code, so they get the same settings.
var backendSettings = [
  { name: 'AZURE_SQL_SERVER', value: sqlServerAddress }
  { name: 'AZURE_SQL_DATABASE', value: sqlDatabaseName }
  { name: 'AZURE_STORAGE_ENDPOINT', value: storage.outputs.blobEndpoint }
  // Built from the name, so the pipeline needs no role on the Foundry resource.
  { name: 'AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT', value: 'https://${foundryName}.services.ai.azure.com/' }
  { name: 'AZURE_OPENAI_DEPLOYMENT', value: modelDeploymentName }
  {
    name: 'FOUNDRY_PROJECT_ENDPOINT'
    value: 'https://${foundryName}.services.ai.azure.com/api/projects/${foundryProjectName}'
  }
]

module storage 'modules/storage.bicep' = {
  name: '${deployment().name}-storage'
  params: {
    location: location
    accountName: storageAccountName
  }
}

// The app never exists without its login. It also needs its identity to exist already.
module containerApp 'modules/container-app.bicep' = if (!empty(loginClientId)) {
  name: '${deployment().name}-container-app'
  params: {
    location: location
    name: containerAppName
    environmentName: containerAppsEnvironmentName
    environmentResourceGroupName: containerAppsEnvironmentResourceGroupName
    identityName: appIdentityName
    image: containerImage
    port: containerPort
    loginClientId: loginClientId
    settings: backendSettings
  }
}

// Like the app, it needs the shared environment and the identity to exist already.
module cleanupJob 'modules/container-app-job.bicep' = if (!empty(loginClientId)) {
  name: '${deployment().name}-container-app-job'
  params: {
    location: location
    name: cleanupJobName
    environmentName: containerAppsEnvironmentName
    environmentResourceGroupName: containerAppsEnvironmentResourceGroupName
    identityName: appIdentityName
    image: containerImage
    settings: backendSettings
  }
}

@description('Address the backend connects to.')
output sqlServerAddress string = sqlServerAddress

@description('Name of the database that stores the reviews.')
output sqlDatabaseName string = sqlDatabaseName

@description('Address of the file storage, for the backend.')
output storageEndpoint string = storage.outputs.blobEndpoint

@description('Address people open in the browser.')
output appUrl string = containerApp.?outputs.appUrl ?? ''
