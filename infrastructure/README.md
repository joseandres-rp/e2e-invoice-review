# Invoice Review infrastructure

Bicep files for the project's Azure resources, and for the Container Apps environment it shares with other projects.

| Resource | Name | Notes |
| --- | --- | --- |
| SQL server | `sql-invoice-review-sandbox` | Microsoft Entra sign-in only, no SQL password |
| Database | `sqldb-invoice-review-sandbox` | Free offer, pauses when the monthly allowance runs out |

The SQL resources go into the existing resource group `rg-invoice-review-sandbox`. The group also holds resources that are not managed here, so never delete it.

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

Preview first. It must show two resources to create and none to change or delete:

```powershell
az deployment group what-if --name infra-invoice-review-sandbox-manual --resource-group rg-invoice-review-sandbox --template-file infrastructure/main.bicep --parameters '@infrastructure/main.parameters.json' --parameters sqlAdministratorLogin=$login sqlAdministratorObjectId=$objectId
```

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

The firewall blocks every address at first. Allow your own, and choose a name that describes the computer:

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

It gets two SQL roles on this resource group, and no rights over the other resources in it:

```powershell
$appId = az ad app create --display-name sp-invoice-review-sandbox --query appId -o tsv
$spId = az ad sp create --id $appId --query id -o tsv
$groupId = az group show --name rg-invoice-review-sandbox --query id -o tsv
az role assignment create --assignee-object-id $spId --assignee-principal-type ServicePrincipal --role "SQL Server Contributor" --scope $groupId
az role assignment create --assignee-object-id $spId --assignee-principal-type ServicePrincipal --role "SQL Security Manager" --scope $groupId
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

The repository is public, so its workflow logs are public too. GitHub hides the values of secrets in logs, but not of variables, so all five must stay secrets.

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

## What the pipelines do

- **Infrastructure check** runs on pull requests. It lints and builds the Bicep files and has no access to Azure.
- **Infrastructure deploy** runs when these files change on `main`, or by hand. It ignores `core/`. The **Preview the Azure changes** job shows what would change. The **Deploy to Azure** job then waits until you approve it.

In Azure, open **Deployments** in the resource group. `infra-invoice-review-sandbox-12` is workflow run 12, and `infra-invoice-review-sandbox-12-sql` is its SQL module.

`main` only accepts pull requests, so every change goes through the check first. To approve a deployment, open the run under **Actions**, read the log of the **Preview the Azure changes** job, then choose **Review deployments**. If Azure was changed while the run was waiting, reject it and run the workflow again for a fresh preview.

## Clean up

This deletes the server, the database, and all stored reviews. It cannot be undone, and it leaves the rest of the group alone. Never delete `rg-core-sandbox`, because other projects use it:

```powershell
az sql server delete --resource-group rg-invoice-review-sandbox --name sql-invoice-review-sandbox
```
