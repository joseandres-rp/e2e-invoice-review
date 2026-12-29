// Container app: runs the screens and the API in the shared environment, behind a Microsoft login.

@description('Region of the app. It must be the region of the environment.')
param location string

@description('Name of the app.')
@minLength(2)
@maxLength(32)
param name string

@description('Name of the shared Container Apps environment.')
@minLength(2)
@maxLength(32)
param environmentName string

@description('Resource group of the shared environment. It must be in the same subscription as the app.')
@minLength(1)
@maxLength(90)
param environmentResourceGroupName string

@description('Name of the managed identity the app signs in with. A person creates it by hand.')
@minLength(3)
@maxLength(128)
param identityName string

@description('Container image to run.')
param image string

@description('Port the container listens on.')
param port int

@description('Client ID of the Microsoft Entra app that people sign in to.')
@minLength(36)
@maxLength(36)
param loginClientId string

@description('Settings of the backend. None may be a secret.')
param settings { name: string, value: string }[]

resource environment 'Microsoft.App/managedEnvironments@2026-07-01' existing = {
  scope: resourceGroup(environmentResourceGroupName)
  name: environmentName
}

resource appIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' existing = {
  name: identityName
}

resource app 'Microsoft.App/containerApps@2026-07-01' = {
  name: name
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${appIdentity.id}': {}
    }
  }
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        allowInsecure: false
        targetPort: port
      }
    }
    template: {
      containers: [
        {
          name: 'app'
          image: image
          resources: {
            cpu: json('0.5')
            memory: '1Gi'
          }
          env: concat(settings, [
            {
              // Tells the Azure sign-in which identity to use.
              name: 'AZURE_CLIENT_ID'
              value: appIdentity.properties.clientId
            }
          ])
        }
      ]
      // Sleeps when nobody uses it. One copy at most, which also limits the cost.
      scale: {
        minReplicas: 0
        maxReplicas: 1
      }
    }
  }
}

// Azure checks the login before a request reaches the app, for every address without exception.
resource login 'Microsoft.App/containerApps/authConfigs@2026-07-01' = {
  parent: app
  name: 'current'
  properties: {
    platform: {
      enabled: true
    }
    globalValidation: {
      unauthenticatedClientAction: 'RedirectToLoginPage'
      redirectToProvider: 'azureactivedirectory'
    }
    httpSettings: {
      requireHttps: true
    }
    identityProviders: {
      azureActiveDirectory: {
        enabled: true
        registration: {
          // Only this directory, and no client secret: the app only needs to know who signed in.
          clientId: loginClientId
          openIdIssuer: '${az.environment().authentication.loginEndpoint}${tenant().tenantId}/v2.0'
        }
      }
    }
  }
}

@description('Address people open in the browser.')
output appUrl string = 'https://${app.properties.configuration.ingress.fqdn}'
