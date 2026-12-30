# Architecture

This page describes the application built from the [client brief](client-brief.md). It runs on a developer's computer, and in Azure Container Apps for invited people.

[![Architecture of Invoice Review: a person signs in with Microsoft and uses one container app, which calls Document Intelligence and three Foundry agents, and keeps its documents in Blob Storage and Azure SQL](architecture.svg)](architecture.svg)

Select the diagram to open it at full size.

## At a glance

- **One way in.** The screens and the API share one address, behind a Microsoft login. Only the static welcome page is public.
- **Two independent readings.** Document Intelligence and an AI agent both read every invoice and receipt.
- **AI suggests, a person decides.** Fixed rules check the values. The reviewer approves, rejects, or asks for a correction email, which the app never sends.
- **Data for one day.** Files and results are deleted every night (UTC).
- **No keys.** One managed identity signs in to every Azure service.

## Decisions behind the diagram

### Reading and checking

- Document Intelligence is primary. The agent only fills values it missed, and the reviewer sees where the two disagree.
- What the AI read is never changed. Corrections and decisions are saved next to it.
- Checks are calculated when a document is opened and again before it is approved. An error blocks approval, a warning doesn't.
- Fixed rules, not AI, decide which problems a supplier can fix.

### Agents

- Their instructions and output formats are defined in this repository, not in the portal.
- Every published version carries a fingerprint of its definition, and the app calls the version that matches its own code. Publishing a change never affects an app that is already running, and an older release gets its own agents back.
- Foundry doesn't keep the conversations, but its traces do hold the values and answers, not the file. That is fine for fictional samples. Real invoices would need a decision about how long to keep them.

### Data and access

- Browsers only get the original files through the API.
- The nightly job looks at the files first and only wakes the database when there is something to delete. The files go last, so the next run finishes one that failed.
- The platform checks the login, so the app has no login code. On a developer's computer, the app signs in to Azure as the developer.
- The welcome page never calls the API, so visitors can't cause AI costs or wake the app.

### Code

- Endpoints handle HTTP, a service runs the workflow, and a repository owns the database queries.
- Provider adapters turn Azure responses into the app's own data shapes, so the finance rules never depend on Azure.
- Processing sends one JSON line per step, so the screen shows real progress.
- Environment values are read in one backend module and one frontend module.

## Where things are

| Part | Code |
| --- | --- |
| HTTP endpoints | `backend/app/api/` |
| Document workflow | `backend/app/documents/service.py` |
| Finance rules | `backend/app/documents/validation/` |
| Corrections, and merging both readings | `backend/app/documents/review/` |
| Azure SQL queries and the table | `backend/app/documents/database/` |
| Nightly deletion | `backend/app/documents/cleanup.py` |
| Processing steps, and two of the agents | `backend/app/pipelines/` |
| Correction email, and its agent | `backend/app/correction_email/` |
| Provider adapters | `backend/app/services/` |
| Review screens | `frontend/src/` |

## Flow

```mermaid
flowchart LR
    user[Finance administrator] --> ui[React review UI]
    ui --> api[FastAPI]
    api --> providers[Azure provider adapters]
    providers --> readings[Two independent readings]
    agents[Foundry agents] --- providers
    readings --> merged[Merged document data]
    merged --> rules[Deterministic finance rules]
    api --> blob[(Blob Storage)]
    rules --> db[(Azure SQL)]
    db --> ui
    ui -->|corrections, decision, or email request| api
```
