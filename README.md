# Invoice Review

![Invoice Review: two AI readings, fixed finance rules, and a person who decides](frontend/public/social-preview.png)

An end-to-end application that reviews invoices and receipts for a fictional company, Northstar Facilities B.V. It combines two AI readings, fixed finance rules, and a person who decides.

1. Upload a PDF or image, in English, Dutch, German, or French.
2. Azure AI Document Intelligence and an AI agent each read it. The app merges both readings and shows where they differ.
3. Fixed rules check VAT IDs, totals, dates, and duplicates. A second agent suggests a ledger account.
4. A person corrects the values and approves or rejects. For a supplier's mistake, a third agent drafts an email. The app never sends it.

> Inspired by and built from [daveebbelaar/e2e-invoice-review](https://github.com/daveebbelaar/e2e-invoice-review) and its [tutorial](https://learn.datalumina.com/docs/invoice-review), and extended since.

The [welcome page](https://joseandres-rp.github.io/e2e-invoice-review/) is open to everyone. The app itself is invitation only, because every document costs paid AI calls.

## Architecture

One container app in Azure serves the screens and the API, behind a Microsoft login. It calls the AI services and keeps each document for one day. [The architecture page](docs/architecture.md) explains the decisions behind it.

[![Architecture of Invoice Review in Azure, from the Microsoft login to the container app, the AI services, and the storage](docs/architecture.svg)](docs/architecture.md)

## Project layout

| Folder | Contents |
| --- | --- |
| [backend](backend/README.md) | The FastAPI service, with a list of every endpoint |
| [frontend](frontend/README.md) | The React screens, and the public welcome page |
| [infrastructure](infrastructure/README.md) | Bicep files that the pipelines deploy to Azure, without keys or passwords |
| [samples](samples/README.md) | 13 fictional documents to try |
| [docs](docs/architecture.md) | [Client brief](docs/client-brief.md), [architecture](docs/architecture.md), and [pricing](docs/pricing.md) |
| [.github/workflows](.github/workflows) | Pipelines that check every pull request, release the app and its Azure resources after a person approves, and publish the welcome page |

## Prerequisites

- Python 3.12 or newer
- uv
- Node.js 24 or newer, or 22.13 or newer within version 22
- pnpm 12
- Azure CLI, signed in with `az login`, to reach Azure. No keys are used

## Install

```bash
cd backend
uv sync --locked

cd ../frontend
pnpm install --frozen-lockfile
```

Turn on the commit check, which keeps local notes and experiments out of the repository:

```bash
git config core.hooksPath .githooks
```

Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env`, then add your own Azure addresses to the backend file. It contains no keys.

Your Azure account needs these roles. Owner alone is not enough to read data:

| Role | On |
| --- | --- |
| Cognitive Services User | The resource that runs Document Intelligence. It needs an address of its own, because a regional one refuses this sign-in |
| Foundry User | The Foundry project with the agents |
| Storage Blob Data Contributor | The storage account, which needs a private container named `documents` |

You also need an Azure SQL database that you can administer with Microsoft Entra, and a firewall rule for your computer. [The infrastructure page](infrastructure/README.md) lists every Azure resource. Then create the table once:

```bash
cd backend
uv run --locked --no-sync python -m scripts.create_tables
```

Publish the agents to your Foundry project. Repeat this after changing their instructions, output format, or model:

```bash
uv run --locked --no-sync python -m scripts.publish_agents
```

## Run

Start each server in its own terminal, from the repository root:

```bash
uv run --directory backend --locked --no-sync uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```bash
cd frontend
pnpm run dev
```

Open `http://localhost:5173`. Every processed document costs Azure calls. Results are saved in Azure SQL, and the original files in Azure Blob Storage. The first request can take a minute while the database wakes up.

## Container image

The [Dockerfile](Dockerfile) puts the screens and the API in one image that listens on port 8000. Don't host it without a login in front of it: the app has none of its own.

## Release

- **App check** runs on every pull request. It lints both parts, tests the backend, builds the welcome page and the image, and starts the image.
- **App deploy** runs when the app changes on `main`, or by hand. It publishes the image, named after the commit, and waits. After you approve it under **Actions**, it publishes the agents that changed and releases the image to Azure, for the app and for the job that deletes old documents every night. The previous version stays online until the new one is ready.
- **Infrastructure check** and **Infrastructure deploy** do the same for the Bicep files. See [the infrastructure page](infrastructure/README.md#pipelines).

The first time, make the image public, so Azure can download it without a password: open the package on GitHub, then **Package settings → Change visibility**. The image contains only code from this repository.

To go back to an earlier version within 30 days, open its run of **App deploy** and choose **Re-run all jobs**. Then approve it. After that, revert the change on `main`.

### Welcome page

[![The public welcome page: what the app does in three steps, and why it is invitation only](docs/welcome-page.png)](https://joseandres-rp.github.io/e2e-invoice-review/)

**Welcome page deploy** runs when the public page changes on `main`, or by hand, and publishes it on GitHub Pages without an approval. It has no access to Azure. It needs two settings in GitHub, once:

- Under **Settings → Pages**, choose **GitHub Actions** as the source.
- Under **Settings → Secrets and variables → Actions → Variables**, add `APP_URL` with the address of the hosted app.

## Check your changes

The pull request pipeline runs these too:

```bash
cd backend
uv run --locked --no-sync ruff check .
uv run --locked --no-sync ruff format --check .
uv run --locked --no-sync pytest

cd ../frontend
pnpm run lint
pnpm run build
pnpm run build:welcome
```
