// Azure Blob Storage: one account and the private container with the original files.

@description('Region of the storage account.')
param location string

@description('Name of the storage account. It must be unique across Azure.')
@minLength(3)
@maxLength(24)
param accountName string

resource account 'Microsoft.Storage/storageAccounts@2026-09-01' = {
  name: accountName
  location: location
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    accessTier: 'Hot'
    // Microsoft Entra sign-in only, so there is no account key to store or leak.
    allowSharedKeyAccess: false
    defaultToOAuthAuthentication: true
    allowBlobPublicAccess: false
    allowCrossTenantReplication: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
    // The address is public, because the app has no fixed IP. Only identities with a role get in.
    publicNetworkAccess: 'Enabled'
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2026-09-01' = {
  parent: account
  name: 'default'
  properties: {
    // A week to recover from a mistake. A file deleted in the app is really gone after that.
    deleteRetentionPolicy: {
      enabled: true
      days: 7
    }
    containerDeleteRetentionPolicy: {
      enabled: true
      days: 7
    }
  }
}

resource documents 'Microsoft.Storage/storageAccounts/blobServices/containers@2026-09-01' = {
  parent: blobService
  name: 'documents' // The backend expects this name.
  properties: {
    publicAccess: 'None'
  }
}

@description('Address of the file storage, for the backend.')
output blobEndpoint string = account.properties.primaryEndpoints.blob
