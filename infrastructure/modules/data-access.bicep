// Lets one identity use the stored files and the AI services, and nothing else.

@description('Object ID of the identity.')
@minLength(36)
@maxLength(36)
param principalId string

@description('Kind of identity.')
@allowed([
  'ServicePrincipal'
  'User'
])
param principalType string

@description('Name of the storage account with the original files.')
@minLength(3)
@maxLength(24)
param storageAccountName string

@description('Name of the Foundry resource that reads documents and runs the model.')
@minLength(2)
@maxLength(64)
param foundryName string

resource documents 'Microsoft.Storage/storageAccounts/blobServices/containers@2026-09-01' existing = {
  name: '${storageAccountName}/default/documents'
}

resource foundry 'Microsoft.CognitiveServices/accounts@2026-09-01' existing = {
  name: foundryName
}

// Read, write, and delete files.
resource storageBlobDataContributor 'Microsoft.Authorization/roleDefinitions@2022-04-01' existing = {
  scope: subscription()
  name: 'ba92f5b4-2d11-453d-a403-e96b0029c9fe'
}

// Covers both Document Intelligence and the model. The narrower OpenAI role covers only the model.
resource cognitiveServicesUser 'Microsoft.Authorization/roleDefinitions@2022-04-01' existing = {
  scope: subscription()
  name: 'a97b65f3-24c7-4388-baec-2e87135dc908'
}

resource files 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: documents
  name: guid(documents.id, principalId, storageBlobDataContributor.id)
  properties: {
    principalId: principalId
    principalType: principalType
    roleDefinitionId: storageBlobDataContributor.id
  }
}

resource aiServices 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: foundry
  name: guid(foundry.id, principalId, cognitiveServicesUser.id)
  properties: {
    principalId: principalId
    principalType: principalType
    roleDefinitionId: cognitiveServicesUser.id
  }
}
