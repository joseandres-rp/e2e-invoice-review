# Invoice Review

> Inspired by and built from [daveebbelaar/e2e-invoice-review](https://github.com/daveebbelaar/e2e-invoice-review).

An end-to-end invoice and receipt review application, built step by step. The goal is a workflow for Northstar Facilities B.V. that combines Azure document extraction, deterministic finance rules, Azure SQL persistence, and a human review interface.

Tutorial: <https://learn.datalumina.com/docs/invoice-review>

## What is included

- The client brief and the starter project architecture
- A fictional 13-document multilingual corpus
- Safe environment templates
- Exact dependency pins and lockfiles
- A FastAPI backend that reads each document with two AI services, merges and checks the values, suggests a ledger account, and saves the result
- A React frontend to preview a document, follow its processing live, correct it, and approve or reject it, with a history of earlier ones
- An email draft that asks the supplier to correct an invoice, in English, Dutch, German, or French. The app never sends it
- Bicep files for everything it needs in Azure, without keys or passwords, described in [infrastructure](infrastructure/README.md)
- GitHub Actions pipelines that check every pull request, and release to Azure after a person approves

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

Deploy the database and allow your computer through its firewall with [the infrastructure guide](infrastructure/README.md), then create its table once:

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

- **App check** runs on every pull request. It lints both parts, builds the image, and starts it.
- **App deploy** runs when the app changes on `main`, or by hand. It publishes the image, named after the commit, and waits. After you approve it under **Actions**, it publishes the agents that changed and releases the image to Azure. The previous version stays online until the new one is ready.

The first time, make the image public, so Azure can download it without a password: open the package on GitHub, then **Package settings → Change visibility**. The image contains only code from this repository.

To go back to an earlier version within 30 days, open its run of **App deploy** and choose **Re-run all jobs**. Then approve it. After that, revert the change on `main`.

## Verify the installation

```bash
cd backend
uv sync --locked

cd ../frontend
pnpm install --frozen-lockfile
```

Start with [the client brief](docs/client-brief.md), then follow the [complete tutorial](https://learn.datalumina.com/docs/invoice-review).
