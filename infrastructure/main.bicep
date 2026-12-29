targetScope = 'resourceGroup'

@description('Region for all resources. The first free database fixes the region of every later free database in the subscription.')
param location string = resourceGroup().location

@description('Name of the SQL server. It must be unique across Azure.')
@minLength(1)
@maxLength(63)
param sqlServerName string

@description('Name of the database that stores the reviews.')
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

@description('Sign-in name of the Microsoft Entra user who administers the SQL server. Pass it when deploying; never commit it.')
param sqlAdministratorLogin string

@description('Object ID of the Microsoft Entra user who administers the SQL server. Pass it when deploying; never commit it.')
@minLength(36)
@maxLength(36)
param sqlAdministratorObjectId string

// The app and the nightly job run the same code, so they get the same settings.
var backendSettings = [
  { name: 'AZURE_SQL_SERVER', value: sql.outputs.serverAddress }
  { name: 'AZURE_SQL_DATABASE', value: sql.outputs.databaseName }
  { name: 'AZURE_STORAGE_ENDPOINT', value: storage.outputs.blobEndpoint }
  // Built from the name, so the pipeline needs no role on the Foundry resource.
  { name: 'AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT', value: 'https://${foundryName}.services.ai.azure.com/' }
  { name: 'AZURE_OPENAI_DEPLOYMENT', value: modelDeploymentName }
  {
    name: 'FOUNDRY_PROJECT_ENDPOINT'
    value: 'https://${foundryName}.services.ai.azure.com/api/projects/${foundryProjectName}'
  }
]

module sql 'modules/sql.bicep' = {
  name: '${deployment().name}-sql'
  params: {
    location: location
    serverName: sqlServerName
    databaseName: sqlDatabaseName
    administratorLogin: sqlAdministratorLogin
    administratorObjectId: sqlAdministratorObjectId
  }
}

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
output sqlServerAddress string = sql.outputs.serverAddress

@description('Name of the database that stores the reviews.')
output sqlDatabaseName string = sql.outputs.databaseName

@description('Address of the file storage, for the backend.')
output storageEndpoint string = storage.outputs.blobEndpoint

@description('Address people open in the browser.')
output appUrl string = containerApp.?outputs.appUrl ?? ''
