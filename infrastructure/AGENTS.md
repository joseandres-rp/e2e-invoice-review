# Infrastructure agent instructions

Read [../AGENTS.md](../AGENTS.md) first. The root file contains the project-wide boundaries and verification policy. This file adds infrastructure-specific conventions.

## Scope

- This folder only holds what the pipelines deploy. New Azure resources are defined here with Bicep.
- What a person deploys or runs by hand belongs in `playground/infrastructure/`, which is never committed: the app's identity and all permissions, the shared environment and SQL server, the app's database, and the setup guide. If that folder is missing on this computer, ask before recreating anything.
- When this folder depends on something made by hand, name it under "What must exist first" in `README.md`, without the commands.
- Deploy only to the existing resource group `rg-invoice-review-sandbox`. Do not create other resource groups. Two shared groups are the exceptions, in the same subscription, because Azure requires that for an app and its environment:
  - `rg-core-sandbox` holds the Container Apps environment `cae-core-sandbox`, its logs in `log-core-sandbox`, and the SQL server `sql-core-sandbox`. Each app has its own database on that server.
  - `rg-foundry-sandbox` holds `aif-core-sandbox` and its Key Vault `kvaifcoresandbox`. Each app has its own Foundry project there. Azure keeps a project in the group of its Foundry resource.
- Other projects depend on the shared resources. A person deploys them by hand, and this app's database too; this project's pipeline never changes them.
- `rg-invoice-review-sandbox` also holds resources that are not managed here, such as the app's identity and Application Insights. Never deploy in complete mode, which deletes everything missing from the template, and never delete the group.

## Layout

```text
infrastructure/
├── main.bicep               # Entry point: composes the modules
├── main.parameters.json     # Values for main.bicep, including resource names
├── modules/                 # One file per Azure service
├── bicepconfig.json         # Linter rules
└── README.md                # Resources, prerequisites, and pipelines
```

The pipelines are `infrastructure-check.yml` and `infrastructure-deploy.yml` in `.github/workflows/`.

## Naming

- Follow the pattern `<type>-invoice-review-sandbox`, with Microsoft's standard abbreviation as the type, such as `sqldb`, `caj`, `log`, or `appi`. Shared resources use `<type>-core-sandbox`.
- Always propose a name and wait for approval before writing it in a file, even when it follows the pattern.
- Check that a globally unique name is available before proposing it.
- Keep resource names in the parameters file. Do not generate them with `uniqueString()`.
- Give every deployment a descriptive name, so its history in Azure is easy to read. Never leave the default, such as `main`:
  - Pipeline: `infra-invoice-review-sandbox-<run number>`, set with `--name`.
  - By hand: `infra-invoice-review-sandbox-manual`, `access-invoice-review-sandbox-manual` for the permissions, `database-invoice-review-sandbox-manual` for the database, or `core-sandbox-manual` for the core resources.
  - Module: `<deployment name>-<module>`, set with `name: '${deployment().name}-storage'`.

## Bicep style

- `main.bicep` only composes modules. Each file in `modules/` owns one service.
- Use JSON parameter files, not `.bicepparam`. Name each one after its Bicep file: `main.bicep` goes with `main.parameters.json`.
- Use the latest stable API version. A `-preview` version needs a comment explaining why.
- Use lowerCamelCase. Leave "name" out of symbolic names: `server`, not `serverName`.
- Add `@description()` to every parameter and output, and length limits to parameters used as resource names.
- Parameterize only what can change between deployments. Fixed choices belong in the module.
- Defaults must be the safest and cheapest option. Take the region from the resource group.
- Reference resources by symbolic name, `parent`, and `existing`. Avoid `resourceId()`, `reference()`, and manual `dependsOn`.
- Output only what another module, the backend, or a person needs.
- Comment on why a setting was chosen, not what it does.

## Security and cost

- Never put secrets, email addresses, account IDs, or IP addresses in templates, parameter files, or outputs. Pass them when deploying.
- Every resource uses managed identity instead of keys, and gets only the rights it needs. Turn key sign-in off where the service allows it. Mark a secret that cannot be avoided with `@secure()`.
- Keep the database on the free offer with `freeLimitExhaustionBehavior: 'AutoPause'`. `BillOverUsage` cannot be undone.
- Anything that can cost money needs explicit approval and an update to `docs/pricing.md`.

## Pipelines

- Give every workflow, job, and step a descriptive `name`, including steps that only use an action. Start jobs and steps with a verb and say what they act on: `Sign in to Azure`, not `Login`.
- Sign in to Azure with OpenID Connect. Never store an Azure password or key in GitHub.
- Pull requests get no access to Azure. Only the `main` branch deploys, and it only accepts pull requests.
- Preview and deploy are separate jobs. The deploy job uses the `sandbox` environment, which must require a reviewer and allow only `main`. Never remove the environment from the job.
- Workflow logs are public. Pass personal details and account IDs as secrets, never as variables, and do not print them.
- Pin every action to a full commit SHA, with its version in a comment.
- Grant workflows the fewest permissions that work, and the Azure identity the narrowest roles on this resource group only. It must never be able to assign roles: a person deploys the permissions by hand.

## Verification

Lint must pass without warnings:

```bash
az bicep lint --file infrastructure/main.bicep
```

Read the `what-if` output before every deployment. It must not change or delete anything unexpected. The pipeline shows it in **Preview the Azure changes**.

Never deploy, delete resources, or change Azure roles without explicit approval.
