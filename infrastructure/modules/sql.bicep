// Azure SQL: one server and one serverless database on the free offer.

@description('Region of the server and the database.')
param location string

@description('Name of the SQL server. It must be unique across Azure.')
@minLength(1)
@maxLength(63)
param serverName string

@description('Name of the database.')
@minLength(1)
@maxLength(128)
param databaseName string

@description('Sign-in name of the Microsoft Entra user who administers the server.')
param administratorLogin string

@description('Object ID of the Microsoft Entra user who administers the server.')
@minLength(36)
@maxLength(36)
param administratorObjectId string

resource server 'Microsoft.Sql/servers@2025-01-01' = {
  name: serverName
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    // Microsoft Entra sign-in only, so there is no SQL password to store or leak.
    administrators: {
      administratorType: 'ActiveDirectory'
      azureADOnlyAuthentication: true
      login: administratorLogin
      principalType: 'User'
      sid: administratorObjectId
      tenantId: tenant().tenantId
    }
    minimalTlsVersion: '1.2'
    // The address is public, but the firewall only allows Azure and the IPs added by hand. See README.md.
    publicNetworkAccess: 'Enabled'
  }
}

// Lets the hosted app in, which has no fixed IP. This includes other customers' Azure services, so
// the Microsoft Entra sign-in is what protects the data. Azure reserves 0.0.0.0 for this rule.
resource azureServices 'Microsoft.Sql/servers/firewallRules@2025-01-01' = {
  parent: server
  name: 'AllowAllWindowsAzureIps'
  properties: {
    startIpAddress: '0.0.0.0'
    endIpAddress: '0.0.0.0'
  }
}

resource database 'Microsoft.Sql/servers/databases@2025-01-01' = {
  parent: server
  name: databaseName
  location: location
  sku: {
    name: 'GP_S_Gen5'
    tier: 'GeneralPurpose'
    family: 'Gen5'
    capacity: 2
  }
  properties: {
    useFreeLimit: true
    // Pause until next month instead of charging when the free allowance runs out.
    freeLimitExhaustionBehavior: 'AutoPause'
    maxSizeBytes: 34359738368 // 32 GB, the most the free offer includes.
    requestedBackupStorageRedundancy: 'Local'
  }
}

@description('Address clients connect to.')
output serverAddress string = server.properties.fullyQualifiedDomainName

@description('Name of the database.')
output databaseName string = database.name
