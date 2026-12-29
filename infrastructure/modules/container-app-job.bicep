// Container Apps job: deletes the documents of earlier days, every night, even if nobody uses the app.

@description('Region of the job. It must be the region of the environment.')
param location string

@description('Name of the job.')
@minLength(2)
@maxLength(32)
param name string

@description('Name of the shared Container Apps environment.')
@minLength(2)
@maxLength(32)
param environmentName string

@description('Resource group of the shared environment. It must be in the same subscription as the job.')
@minLength(1)
@maxLength(90)
param environmentResourceGroupName string

@description('Name of the managed identity the job signs in with. It is the one of the app.')
@minLength(3)
@maxLength(128)
param identityName string

@description('Container image to run. It is the one of the app.')
param image string

@description('Settings of the backend. None may be a secret.')
param settings { name: string, value: string }[]

resource environment 'Microsoft.App/managedEnvironments@2026-07-01' existing = {
  scope: resourceGroup(environmentResourceGroupName)
  name: environmentName
}

resource jobIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: identityName
}

resource job 'Microsoft.App/jobs@2026-07-01' = {
  name: name
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${jobIdentity.id}': {}
    }
  }
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      triggerType: 'Schedule'
      scheduleTriggerConfig: {
        // UTC. Five minutes after midnight, so a document that is being saved then is complete.
        cronExpression: '5 0 * * *'
        parallelism: 1
        replicaCompletionCount: 1
      }
      // Seconds. Waking the database takes about a minute.
      replicaTimeout: 600
      // The cleanup can safely run again. Files that remain are found the next night.
      replicaRetryLimit: 2
    }
    template: {
      containers: [
        {
          name: 'cleanup'
          image: image
          command: [
            'python'
            '-m'
            'app.documents.cleanup'
          ]
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: concat(settings, [
            {
              // Tells the Azure sign-in which identity to use.
              name: 'AZURE_CLIENT_ID'
              value: jobIdentity.properties.clientId
            }
          ])
        }
      ]
    }
  }
}
