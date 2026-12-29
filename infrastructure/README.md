# Invoice Review infrastructure

The Azure resources that GitHub Actions deploys, written in Bicep.

| Resource | Name | Notes |
| --- | --- | --- |
| SQL server | `sql-invoice-review-sandbox` | Microsoft Entra sign-in only, no SQL password |
| Database | `sqldb-invoice-review-sandbox` | Free offer, pauses when the monthly allowance runs out |
| Storage account | `stinvoicereviewsandbox` | Original files in the private container `documents`. No account keys |
| Container app | `ca-invoice-review-sandbox` | The screens and the API, behind a Microsoft login. Sleeps when unused |
| Scheduled job | `caj-invoice-review-sandbox` | Deletes the documents of earlier days at 00:05 UTC. Runs the image of the app |

## Files

```text
infrastructure/
├── main.bicep              # Entry point: composes the modules
├── main.parameters.json    # Resource names and other values
├── modules/
│   ├── sql.bicep           # SQL server, database, and firewall
│   ├── storage.bicep       # Storage account and container
│   ├── container-app.bicep # The hosted app and its login
│   └── container-app-job.bicep # The nightly deletion
└── bicepconfig.json        # Linter rules
```

## What must exist first

A person sets these up once. The files and commands for that are not in this repository, so these Bicep files alone don't build the whole environment.

| What | Name | Why the pipeline doesn't manage it |
| --- | --- | --- |
| Resource group | `rg-invoice-review-sandbox` | It also holds resources from outside this project |
| Container Apps environment and logs | `cae-core-sandbox` and `log-core-sandbox`, in `rg-core-sandbox` | Other projects share them |
| Foundry resource, project, and model | `aif-core-sandbox`, `proj-invoice-review-sandbox`, `gpt-5.6-terra` | Other projects share the resource |
| Identity of the app and the job | `id-invoice-review-sandbox` | It holds permissions, and the pipeline must not be able to hand those out |
| Login of the app | `app-invoice-review-sandbox` in Microsoft Entra | It decides who gets in |
| Identity of GitHub | `sp-invoice-review-sandbox` in Microsoft Entra | It can't create itself. It trusts this repository, so no password is stored |

The app's identity can read and write files in the `documents` container, call the Foundry resource, and read and write rows in the database. It can't change tables.

GitHub's identity can manage SQL, storage, container apps, and jobs in this resource group, and publish agents in the Foundry project. It can't assign roles.

### Secrets in GitHub

The repository is public, so its workflow logs are too. GitHub only hides the values of secrets, so none of these may be a variable:

| Secret | Value |
| --- | --- |
| `AZURE_CLIENT_ID` | Client ID of GitHub's identity |
| `AZURE_TENANT_ID` | Microsoft Entra tenant |
| `AZURE_SUBSCRIPTION_ID` | Azure subscription |
| `SQL_ADMINISTRATOR_LOGIN` | Sign-in name of the person who administers the SQL server |
| `SQL_ADMINISTRATOR_OBJECT_ID` | Object ID of that person |
| `LOGIN_CLIENT_ID` | Client ID of the app's login. Without it, the container app and the job are left out |

The `sandbox` environment in GitHub requires a reviewer and only accepts the `main` branch.

## Pipelines

- **Infrastructure check** runs on pull requests that change these files. It lints and builds them and has no access to Azure.
- **Infrastructure deploy** runs when these files change on `main`, or by hand. **Preview the Azure changes** shows what would change. **Deploy to Azure** then waits for approval. The app image that is running stays in place, and the job gets the same one.

**App check** and **App deploy** handle the app itself, and **Welcome page deploy** the public page on GitHub Pages. See the [main README](../README.md#release).

### Check the nightly deletion

In the Azure portal, open `caj-invoice-review-sandbox` and choose **Execution history**. **Run now** starts it by hand. A failed run is tried twice more, and the next night deletes what is left.

### Approve a deployment

1. Open the run under **Actions** and read the log of **Preview the Azure changes**.
2. Choose **Review deployments** and approve.

If Azure was changed while the run was waiting, reject it and run the workflow again for a fresh preview.

In Azure, **Deployments** in the resource group shows the history. `infra-invoice-review-sandbox-12` is workflow run 12, and `infra-invoice-review-sandbox-12-sql` is its SQL module.
