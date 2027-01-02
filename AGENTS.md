# Invoice Review agent instructions

Read `docs/client-brief.md` and `docs/architecture.md` before changing the project. Also read `docs/build-along.md` if it exists on this computer.

## Stack

- Backend: Python 3.12+, uv, FastAPI, Pydantic v2 with `pydantic-settings`.
- Database: Azure SQL Database through `mssql-python`, with plain SQL and no ORM.
- Files: original documents are stored in Azure Blob Storage.
- Extraction: Azure AI Document Intelligence `prebuilt-invoice` and `prebuilt-receipt`.
- Agents: three Foundry prompt agents with strict structured output, called with the OpenAI SDK: `document-reader`, `ledger-classifier`, and `correction-email`. There is no agent framework.
- VAT checks: local EU structure/checksum validation with `python-stdnum`; no live VIES claim.
- Frontend: Vite, React, TypeScript strict, Tailwind CSS, shadcn/ui on Base UI, pnpm.
- Hosting: Azure Container Apps, one container for the screens and the API. A static public welcome page on GitHub Pages.
- Infrastructure: Bicep and GitHub Actions pipelines. Read `infrastructure/AGENTS.md` before changing it. Its pipeline rules also apply to `app-check.yml`, `app-deploy.yml`, and `welcome-deploy.yml`.
- Verification: Ruff and pytest for the backend; TypeScript, ESLint, and a production build for the frontend; a manual browser walkthrough for the complete flow.

## Layout

```text
backend/          # The API. Endpoints are in app/api/. Read backend/AGENTS.md
frontend/         # The screens. Read frontend/AGENTS.md
infrastructure/   # Only the Bicep files that the pipelines deploy. Read infrastructure/AGENTS.md
samples/          # Fictional documents, with their expected values in manifest.json
docs/             # Client brief, architecture with its diagram, pricing, and the README's screenshot
playground/       # Local only: experiments, and the Azure setup a person does by hand
```

Keep this overview and the layouts in the other `AGENTS.md` files up to date when files move.

## Boundaries

- Azure SDK types stop in the adapters under `backend/app/services/`, except Document Intelligence fields, which the `mapping.py` files in `backend/app/schemas/` read. The adapters all share the sign-in in `azure_credential.py`.
- OpenAI SDK types stop in `backend/app/services/azure_foundry.py`. It publishes and calls the agents.
- Agents are defined only in this repository. Never create or change one in the Foundry portal. After changing instructions, an output format, or the model, run `scripts/publish_agents.py`; the app only calls the version that matches its code.
- The document reviewer receives the original PDF/PNG/JPEG and returns classification plus provider-independent structured fields. Document Intelligence remains primary; deterministic merging only fills its missing fields and exposes provenance.
- The GL categorizer receives normalized invoice fields only.
- The GL catalog and selection validation live in `backend/app/accounting/`; model output never becomes business policy.
- Business rules live in `backend/app/documents/validation/` and must be pure.
- Every HTTP endpoint lives in `backend/app/api/`; orchestration lives in `documents/service.py`; database access lives in `documents/database/repository.py`.
- Settings are read only through `backend/app/config.py` and `frontend/src/lib/env.ts`.
- Deploy all Azure resources to `rg-invoice-review-sandbox`, follow its naming convention, and always ask for approval of a resource name before using it. The exceptions are two shared groups that no pipeline changes: `rg-core-sandbox`, with the Container Apps environment `cae-core-sandbox`, its log workspace `log-core-sandbox`, and the SQL server `sql-core-sandbox` with this app's database; and `rg-foundry-sandbox`, with `aif-core-sandbox`, its Foundry projects, and its Key Vault.
- `infrastructure/` holds only what the pipelines deploy. Files and commands that a person runs by hand belong in `playground/infrastructure/`.
- Every Azure resource uses managed identity instead of keys. Never add a key to the settings.
- Host the app only behind the Microsoft sign-in built into Container Apps, for invited people. Do not write login code of our own.
- The welcome page is the only public part. It is static, never calls the API, and has no access to Azure. Never exempt an address of the app from the login.
- Documents are deleted after the day they were processed (UTC), by one nightly job that runs `backend/app/documents/cleanup.py`. It is the only background work.
- Do not add other queues, workers, batch processing, email ingestion/sending, or accounting integrations.
- Receipt processing uses the same normalized financial-document data and a separate deterministic policy. Live VIES registration lookup remains outside the build.

## Dependencies

- Never add a dependency without asking first.
- Every dependency must earn its place. If only a small function is needed, propose implementing that function locally instead.
- Never run `uv add`, `pip install`, or `pnpm add` without explicit approval.
- When proposing a package, give the exact pinned version and one sentence explaining why it is better than local code.
- Pin direct dependencies exactly and commit `backend/uv.lock` and `frontend/pnpm-lock.yaml`.
- Keep `[tool.uv] add-bounds = "exact"` and `exclude-newer = "7 days"` in `backend/pyproject.toml`.
- Keep `savePrefix: ""`, `minimumReleaseAge: 10080`, and `minimumReleaseAgeStrict: true` in `frontend/pnpm-workspace.yaml`.
- Install with `uv sync --locked` and `pnpm install --frozen-lockfile`.
- Commands that must only run the existing backend environment use `uv run --locked --no-sync`.
- A cooldown exception requires explicit approval, a package/version-specific scope, and an adjacent explanation.

## Local notes

`docs/build-along.md`, `docs/improvements.md`, and everything in `playground/` stay on this computer. Never commit them, not even with `git add -f`, and do not link to them from committed files.

- Update `docs/build-along.md` with every working slice. Include the outcome, why, exact commands, observable result, and checkpoint.
- Update `docs/improvements.md` with every working slice. Include the suggestion and why it's better from a portfolio (to showcase in GitHub to recruiters) and best practices point of view.

## Verification policy

- Unit tests in `backend/tests/` cover deterministic code: business rules, mapping, the workflow, the API, and how provider answers and errors are handled. Add or change a test together with the rule it protects.
- A test never calls Azure, reads `.env`, or needs the network. Use small fakes at the provider boundary.
- A unit test can't show whether an AI answer is good. Never test that with a fake answer.
- Don't test SQL with a fake database. Queries, such as the one that finds duplicates, are checked in the manual walkthrough.
- The frontend has no tests. Types, lint, and the build cover it. Ask before adding a test tool.
- Keep verification proportional: lint and test the backend, type-check/lint/build the frontend, and manually walk through the user story in the browser. Processing the samples makes paid Azure calls, so ask first.

## Secrets and data

Never commit `.env`, Azure keys, uploaded invoices, private documents, or database exports. Generated samples must contain only fictional data.
