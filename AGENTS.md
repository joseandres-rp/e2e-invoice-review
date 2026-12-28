# Invoice Review agent instructions

Read `docs/client-brief.md` and `docs/architecture.md` before changing the project. Also read `docs/build-along.md` if it exists on this computer.

## Stack

- Backend: Python 3.12+, uv, FastAPI, Pydantic v2, `mssql-python`, Azure SQL Database.
- Extraction: Azure AI Document Intelligence `prebuilt-invoice` and `prebuilt-receipt`.
- Agents: three Foundry prompt agents with strict structured output: `document-reader`, `ledger-classifier`, and `correction-email`.
- Files: original documents are stored in Azure Blob Storage.
- Hosting: Azure Container Apps, one container for the screens and the API.
- VAT checks: local EU structure/checksum validation with `python-stdnum`; no live VIES claim.
- Frontend: Vite, React, TypeScript strict, Tailwind CSS, pnpm.
- Infrastructure: Bicep and GitHub Actions pipelines. Read `infrastructure/AGENTS.md` before changing it. Its pipeline rules also apply to `app-check.yml` and `app-deploy.yml`.
- Verification: Ruff for backend; TypeScript, ESLint, production build, explicit live evaluators, and a manual browser walkthrough for the complete flow.

## Boundaries

- Azure SDK types stop in the adapters under `backend/app/services/`. They all share the sign-in in `azure_credential.py`.
- OpenAI SDK types stop in `backend/app/services/azure_foundry.py`. It publishes and calls the agents.
- Agents are defined only in this repository. Never create or change one in the Foundry portal. After changing instructions, an output format, or the model, run `scripts/publish_agents.py`; the app only calls the version that matches its code.
- The document reviewer receives the original PDF/PNG/JPEG and returns classification plus provider-independent structured fields. Document Intelligence remains primary; deterministic merging only fills its missing fields and exposes provenance.
- The GL categorizer receives normalized invoice fields only.
- The GL catalog and selection validation live in `backend/app/accounting/`; model output never becomes business policy.
- Business rules live in `backend/app/invoices/validation.py` and must be pure.
- HTTP concerns live in `routes.py`; orchestration lives in `service.py`; database access lives in `repository.py`.
- Once those modules are introduced, settings are read only through `backend/app/config.py` and `frontend/src/lib/env.ts`.
- Deploy all Azure resources to `rg-invoice-review-sandbox`, follow its naming convention, and always ask for approval of a resource name before using it. The one exception is `rg-core-sandbox`, with the shared Container Apps environment `cae-core-sandbox` and its log workspace `log-core-sandbox`.
- Every Azure resource uses managed identity instead of keys. Never add a key to the settings.
- Host the app only behind the Microsoft sign-in built into Container Apps, for invited people. Do not write login code of our own.
- Do not add queues, workers, batch processing, email ingestion/sending, or accounting integrations.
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

- Do not add automated test suites, `tests/` directories, or `*.test.*` files to this end-to-end teaching project.
- Keep verification proportional and demo-oriented: verify locked installs on the starter; as code is added, lint the backend, type-check/lint/build the frontend, exercise the fictional corpus evaluators when cloud usage is intended, and manually walk through the user story in the browser.
- Keep deterministic business rules and provider boundaries explicit and easy to inspect even though they are not backed by a committed unit-test suite.

## Secrets and data

Never commit `.env`, Azure keys, uploaded invoices, private documents, or database exports. Generated samples must contain only fictional data.
