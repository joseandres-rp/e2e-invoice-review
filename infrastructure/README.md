# Invoice Review infrastructure

Bicep files for the project's Azure resources, and for the Container Apps environment it shares with other projects.

| Resource | Name | Notes |
| --- | --- | --- |
| SQL server | `sql-invoice-review-sandbox` | Microsoft Entra sign-in only, no SQL password |
| Database | `sqldb-invoice-review-sandbox` | Free offer, pauses when the monthly allowance runs out |
| Storage account | `stinvoicereviewsandbox` | Original files in the private container `documents`. No account keys |
| Container app | `ca-invoice-review-sandbox` | The screens and the API, behind a Microsoft login. Sleeps when unused |
| Managed identity | `id-invoice-review-sandbox` | What the hosted app signs in with. No password |

These resources go into the existing resource group `rg-invoice-review-sandbox`. The group also holds resources that are not managed here, so never delete it.

The commands below are for PowerShell, from the repository root. They need the Azure CLI and an account that owns the resource group.

## 1. Preview and deploy

```powershell
az login
az bicep install
az provider register --namespace Microsoft.Sql --wait

$login = az ad signed-in-user show --query userPrincipalName -o tsv
$objectId = az ad signed-in-user show --query id -o tsv
```

You become the administrator of the SQL server. Your details are passed on the command line and are not saved in the repository.

Preview first. It must show six resources to create, three for SQL and three for storage, and none to change or delete:

```powershell
az deployment group what-if --name infra-invoice-review-sandbox-manual --resource-group rg-invoice-review-sandbox --template-file infrastructure/main.bicep --parameters '@infrastructure/main.parameters.json' --parameters sqlAdministratorLogin=$login sqlAdministratorObjectId=$objectId
```

These commands leave the container app out, because it needs the steps in sections 4 to 6 first. An app that already exists stays as it is.

Then deploy, in the same terminal:

```powershell
az deployment group create --name infra-invoice-review-sandbox-manual --resource-group rg-invoice-review-sandbox --template-file infrastructure/main.bicep --parameters '@infrastructure/main.parameters.json' --parameters sqlAdministratorLogin=$login sqlAdministratorObjectId=$objectId --query properties.outputs
```

The first free database fixes the region for every later free database in the subscription. This group is in UK South.

Check that the database is on the free offer. The answer must be `true` and `AutoPause`:

```powershell
az sql db show --resource-group rg-invoice-review-sandbox --server sql-invoice-review-sandbox --name sqldb-invoice-review-sandbox --query "[useFreeLimit, freeLimitExhaustionBehavior]"
```

## 2. Allow your computer

The database firewall lets in Azure services, because the hosted app has no fixed address, and blocks everything else. The Microsoft Entra sign-in still decides who can read the data. Allow your own address, and choose a name that describes the computer:

```powershell
$ip = (Invoke-RestMethod https://api.ipify.org)
az sql server firewall-rule create --resource-group rg-invoice-review-sandbox --server sql-invoice-review-sandbox --name <computer-name> --start-ip-address $ip --end-ip-address $ip
```

Run it again with the same name when your address changes. This rule is not in Bicep, because it is personal and changes often.

To test the connection, open the database in the Azure portal, choose **Query editor**, sign in with Microsoft Entra, and run `SELECT 1`. The database sleeps after 60 idle minutes, so the first attempt can be slow or fail once.

## 3. Connect GitHub

GitHub signs in with OpenID Connect: Azure trusts this repository, so no password is stored. Every deployment waits for a person to approve it.

Finish this section before merging to `main`, and keep to this order.

### Create the approval step

In GitHub, open **Settings → Environments** and create an environment named `sandbox`:

1. Turn on **Required reviewers** and add yourself. If you work alone, leave **Prevent self-review** off, or you can't approve your own deployments.
2. Under **Deployment branches and tags**, choose **Selected branches and tags** and add `main`.

Both settings matter. If the workflow runs before the environment exists, GitHub creates it without any protection. Azure also trusts the environment from any branch, so GitHub has to limit it to `main`.

### Create the identity

It gets two SQL roles and one storage role on this resource group. It has no rights over the other resources in it, and can't hand out permissions:

```powershell
$appId = az ad app create --display-name sp-invoice-review-sandbox --query appId -o tsv
$spId = az ad sp create --id $appId --query id -o tsv
$groupId = az group show --name rg-invoice-review-sandbox --query id -o tsv
az role assignment create --assignee-object-id $spId --assignee-principal-type ServicePrincipal --role "SQL Server Contributor" --scope $groupId
az role assignment create --assignee-object-id $spId --assignee-principal-type ServicePrincipal --role "SQL Security Manager" --scope $groupId
az role assignment create --assignee-object-id $spId --assignee-principal-type ServicePrincipal --role "Storage Account Contributor" --scope $groupId
```

If the identity already exists, only read its ID:

```powershell
$appId = az ad app list --display-name sp-invoice-review-sandbox --query "[0].appId" -o tsv
```

### Trust the repository

Azure needs one trust for each job: the preview runs on the `main` branch, and the deployment runs in the `sandbox` environment. The subject must match exactly what GitHub sends. Repositories created after 15 July 2026 send their numeric IDs too:

| Name | Subject |
| --- | --- |
| `github-main` | `repo:<owner>@<owner-id>/<repo>@<repo-id>:ref:refs/heads/main` |
| `github-sandbox` | `repo:<owner>@<owner-id>/<repo>@<repo-id>:environment:sandbox` |

For a public repository, this builds the first part. Fill in the owner and the repository name:

```powershell
$repo = Invoke-RestMethod https://api.github.com/repos/<owner>/<repo>
$prefix = "repo:$($repo.owner.login)@$($repo.owner.id)/$($repo.name)@$($repo.id)"
```

List the trusts that exist, and create only the missing ones:

```powershell
az ad app federated-credential list --id $appId --query "[].{name:name, subject:subject}" -o table
```

```powershell
$name = "github-sandbox"
$subject = "${prefix}:environment:sandbox"
@{ name = $name; issuer = "https://token.actions.githubusercontent.com"; subject = $subject; audiences = @("api://AzureADTokenExchange") } | ConvertTo-Json | Out-File "$env:TEMP\$name.json" -Encoding ascii
az ad app federated-credential create --id $appId --parameters "@$env:TEMP\$name.json"
```

For the other trust, use `github-main` and `"${prefix}:ref:refs/heads/main"`.

GitHub documents the numeric format for branches only, but the environment subject above works too. If a sign-in step fails, nothing is deployed, and its log shows the subject to copy.

### Add the secrets

Add these as repository secrets, under **Settings → Secrets and variables → Actions**. Both jobs need them, so don't add them to the environment:

| Secret | Value |
| --- | --- |
| `AZURE_CLIENT_ID` | `$appId` |
| `AZURE_TENANT_ID` | `az account show --query tenantId -o tsv` |
| `AZURE_SUBSCRIPTION_ID` | `az account show --query id -o tsv` |
| `SQL_ADMINISTRATOR_LOGIN` | `$login` |
| `SQL_ADMINISTRATOR_OBJECT_ID` | `$objectId` |
| `LOGIN_CLIENT_ID` | From section 6. Until it exists, the pipeline leaves the container app out |

The repository is public, so its workflow logs are public too. GitHub hides the values of secrets in logs, but not of variables, so all six must stay secrets.

## 4. Shared Container Apps environment

`core/` defines `cae-core-sandbox`, where the apps of several projects run, and `log-core-sandbox`, which keeps their logs for 30 days. They live in their own group, `rg-core-sandbox`, in the same subscription as the apps, because Azure refuses an app whose environment is in another one. Deploy them by hand: the pipeline never does.

Register the service, once:

```powershell
az provider register --namespace Microsoft.App --wait
```

Create the group:

```powershell
az group create --name rg-core-sandbox --location uksouth
```

The GitHub identity may add apps to the environment, but not change it. Look up its ID, then preview:

```powershell
$deployer = az ad sp list --display-name sp-invoice-review-sandbox --query "[0].id" -o tsv
```

```powershell
az deployment group what-if --name core-sandbox-manual --resource-group rg-core-sandbox --template-file infrastructure/core/main.bicep --parameters '@infrastructure/core/main.parameters.json' --parameters appDeployerObjectIds="['$deployer']"
```

The first preview shows four resources to create: the environment, its log setting, the log workspace, and one role assignment. Then deploy, in the same terminal:

```powershell
az deployment group create --name core-sandbox-manual --resource-group rg-core-sandbox --template-file infrastructure/core/main.bicep --parameters '@infrastructure/core/main.parameters.json' --parameters appDeployerObjectIds="['$deployer']" --query properties.outputs
```

## 5. Identity and permissions

`access.bicep` creates `id-invoice-review-sandbox` and gives it, and you, two roles:

| Role | Only on | For |
| --- | --- | --- |
| Storage Blob Data Contributor | The `documents` container | Saving, reading, and deleting files |
| Cognitive Services User | `aif-core-sandbox` | Document Intelligence and calling the agents |

It also gives GitHub's identity **Foundry User** on the project `proj-invoice-review-sandbox`, so the pipeline can publish agents. That role can change or delete everything in the project, but nothing outside it.

Owning the resource group is not enough: an owner manages resources, but can't read files or call a model without a key.

Deploy it by hand after the storage exists. Look up both IDs, then preview:

```powershell
$developer = az ad signed-in-user show --query id -o tsv
$publisher = az ad sp list --display-name sp-invoice-review-sandbox --query "[0].id" -o tsv
```

```powershell
az deployment group what-if --name access-invoice-review-sandbox-manual --resource-group rg-invoice-review-sandbox --template-file infrastructure/access.bicep --parameters '@infrastructure/access.parameters.json' --parameters developerObjectIds="['$developer']" agentPublisherObjectIds="['$publisher']"
```

Then deploy, in the same terminal. New permissions can take some minutes to work:

```powershell
az deployment group create --name access-invoice-review-sandbox-manual --resource-group rg-invoice-review-sandbox --template-file infrastructure/access.bicep --parameters '@infrastructure/access.parameters.json' --parameters developerObjectIds="['$developer']" agentPublisherObjectIds="['$publisher']" --query properties.provisioningState
```

`RoleAssignmentExists` means you already have one of these roles, given by hand. Remove that one and deploy again.

The database keeps its own list of users. Open it in the Azure portal, choose **Query editor**, and let the app read and write rows, but not change tables:

```sql
CREATE USER [id-invoice-review-sandbox] FROM EXTERNAL PROVIDER;
ALTER ROLE db_datareader ADD MEMBER [id-invoice-review-sandbox];
ALTER ROLE db_datawriter ADD MEMBER [id-invoice-review-sandbox];
```

## 6. Hosted app and login

Azure checks the login before a request reaches the app. Only people you assign get in.

### Create the login

The address must match the environment's domain exactly:

```powershell
$domain = az resource show --resource-group rg-core-sandbox --resource-type Microsoft.App/managedEnvironments --name cae-core-sandbox --query properties.defaultDomain -o tsv
$loginId = az ad app create --display-name app-invoice-review-sandbox --sign-in-audience AzureADMyOrg --enable-id-token-issuance true --web-redirect-uris "https://ca-invoice-review-sandbox.$domain/.auth/login/aad/callback" --query appId -o tsv
$loginSpId = az ad sp create --id $loginId --query id -o tsv
```

Let in only assigned people, and approve the basic sign-in (name and email) for everyone, so guests don't have to:

```powershell
az ad sp update --id $loginSpId --set appRoleAssignmentRequired=true
az ad app permission grant --id $loginId --api 00000003-0000-0000-c000-000000000000 --scope "openid profile email"
```

Add `$loginId` to GitHub as the repository secret `LOGIN_CLIENT_ID`.

### Let GitHub deploy the app

The pipeline may manage container apps in this group, and attach this one identity to them:

```powershell
$spId = az ad sp list --display-name sp-invoice-review-sandbox --query "[0].id" -o tsv
$groupId = az group show --name rg-invoice-review-sandbox --query id -o tsv
$identityId = az identity show --resource-group rg-invoice-review-sandbox --name id-invoice-review-sandbox --query id -o tsv
az role assignment create --assignee-object-id $spId --assignee-principal-type ServicePrincipal --role "Container Apps Contributor" --scope $groupId
az role assignment create --assignee-object-id $spId --assignee-principal-type ServicePrincipal --role "Managed Identity Operator" --scope $identityId
```

Then run the deployment pipeline. Its result shows the address as `appUrl`.

### Invite or remove a person

1. In the Azure portal, open **Microsoft Entra ID → Users → New user → Invite external user** and send the invitation.
2. Open **Enterprise applications → app-invoice-review-sandbox → Users and groups** and add the person. Add yourself the same way.

To remove someone, delete them from that list. An open session can last up to 8 hours.

## What the pipelines do

- **Infrastructure check** runs on pull requests. It lints and builds the Bicep files and has no access to Azure.
- **App check** and **App deploy** handle the app itself. See the [main README](../README.md#release).
- **Infrastructure deploy** runs when these files change on `main`, or by hand. It ignores `core/` and the permissions in `access.bicep`. It keeps the app image that is running. The **Preview the Azure changes** job shows what would change. The **Deploy to Azure** job then waits until you approve it.

In Azure, open **Deployments** in the resource group. `infra-invoice-review-sandbox-12` is workflow run 12, and `infra-invoice-review-sandbox-12-sql` is its SQL module.

`main` only accepts pull requests, so every change goes through the check first. To approve a deployment, open the run under **Actions**, read the log of the **Preview the Azure changes** job, then choose **Review deployments**. If Azure was changed while the run was waiting, reject it and run the workflow again for a fresh preview.

## Clean up

This deletes the server, the database, all stored reviews, the original files, the hosted app, its identity, and its login. It cannot be undone, and it leaves the rest of the group alone. Never delete `rg-core-sandbox`, because other projects use it:

```powershell
az containerapp delete --resource-group rg-invoice-review-sandbox --name ca-invoice-review-sandbox
az ad app delete --id (az ad app list --display-name app-invoice-review-sandbox --query "[0].appId" -o tsv)
az sql server delete --resource-group rg-invoice-review-sandbox --name sql-invoice-review-sandbox
az storage account delete --resource-group rg-invoice-review-sandbox --name stinvoicereviewsandbox
az identity delete --resource-group rg-invoice-review-sandbox --name id-invoice-review-sandbox
```
