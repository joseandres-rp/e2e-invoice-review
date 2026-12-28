// Container app: runs the screens and the API in the shared environment.

@description('Region of the app. It must be the region of the environment.')
param location string = resourceGroup().location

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

@description('Container image to run.')
param image string

@description('Port the container listens on.')
param port int

resource environment 'Microsoft.App/managedEnvironments@2026-07-01' existing = {
  scope: resourceGroup(environmentResourceGroupName)
  name: environmentName
}

resource app 'Microsoft.App/containerApps@2026-07-01' = {
  name: name
  location: location
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        // Not reachable from the internet until the login is in place.
        external: false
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
