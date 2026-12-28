// The app's identity and who may use the data. A person deploys it by hand, because the pipeline
// must not be able to hand out permissions. Deploy main.bicep first: it creates the storage.
targetScope = 'resourceGroup'

@description('Region of the identity.')
param location string = resourceGroup().location

@description('Name of the managed identity the hosted app signs in with.')
@minLength(3)
@maxLength(128)
param appIdentityName string

@description('Name of the storage account with the original files.')
@minLength(3)
@maxLength(24)
param storageAccountName string

@description('Name of the Foundry resource that reads documents and runs the model.')
@minLength(2)
@maxLength(64)
param foundryName string

@description('Name of the Foundry project that holds the agents.')
@minLength(2)
@maxLength(64)
param foundryProjectName string

@description('Object IDs of the developers who run the app on their own computer. Pass them when deploying; never commit them.')
param developerObjectIds string[] = []

@description('Object IDs of the identities that publish the agents, such as the one GitHub uses. Pass them when deploying; never commit them.')
param agentPublisherObjectIds string[] = []

resource appIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' = {
  name: appIdentityName
  location: location
}

// The app and the developers get the same rights, so the app behaves the same in both places.
module app 'modules/data-access.bicep' = {
  name: '${deployment().name}-app'
  params: {
    principalId: appIdentity.properties.principalId
    principalType: 'ServicePrincipal'
    storageAccountName: storageAccountName
    foundryName: foundryName
  }
}

module developers 'modules/data-access.bicep' = [
  for (objectId, index) in developerObjectIds: {
    name: '${deployment().name}-developer-${index + 1}'
    params: {
      principalId: objectId
      principalType: 'User'
      storageAccountName: storageAccountName
      foundryName: foundryName
    }
  }
]

resource foundry 'Microsoft.CognitiveServices/accounts@2026-09-01' existing = {
  name: foundryName

  resource project 'projects' existing = {
    name: foundryProjectName
  }
}

// Create and change agents. The narrower Foundry Agent Consumer role can only call them.
resource foundryUser 'Microsoft.Authorization/roleDefinitions@2022-04-01' existing = {
  scope: subscription()
  name: '53ca6127-db72-4b80-b1b0-d745d6d5456d'
}

resource agentPublishers 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for objectId in agentPublisherObjectIds: {
    // Only this project, because other projects share the Foundry resource.
    scope: foundry::project
    name: guid(foundry::project.id, objectId, foundryUser.id)
    properties: {
      principalId: objectId
      principalType: 'ServicePrincipal'
      roleDefinitionId: foundryUser.id
    }
  }
]
