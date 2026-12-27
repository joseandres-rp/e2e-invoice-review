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

@description('Sign-in name of the Microsoft Entra user who administers the SQL server. Pass it when deploying; never commit it.')
param sqlAdministratorLogin string

@description('Object ID of the Microsoft Entra user who administers the SQL server. Pass it when deploying; never commit it.')
@minLength(36)
@maxLength(36)
param sqlAdministratorObjectId string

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

@description('Address the backend connects to.')
output sqlServerAddress string = sql.outputs.serverAddress

@description('Name of the database that stores the reviews.')
output sqlDatabaseName string = sql.outputs.databaseName
