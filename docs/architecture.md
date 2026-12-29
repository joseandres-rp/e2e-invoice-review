# Architecture

This page describes the application built from the [client brief](client-brief.md). It runs on a developer's computer, and in Azure Container Apps for invited people.

## Boundaries

- Provider adapters normalize Azure responses before data reaches the domain.
- Two AI services read each document independently. Document Intelligence is primary, and an AI agent only fills values it missed. Disagreements are shown to the reviewer.
- Three Foundry prompt agents read the document, suggest a ledger account, and draft the correction email. Their instructions and output formats are defined in this repository, not in the portal.
- Every published agent version carries a fingerprint of its definition. The app calls the version that matches its own code, so publishing a change never affects an app that is already running, and going back to an older release brings its agents back.
- Foundry doesn't keep the conversations. Its traces do hold the values and answers, but not the file. That is fine for fictional samples; real invoices would need a decision about how long to keep them.
- Deterministic invoice and receipt rules remain separate from model extraction.
- Endpoints own HTTP concerns, a service owns orchestration, and a repository owns Azure SQL access.
- Results are stored in Azure SQL as one row per document. The original files are in a private Azure Blob Storage container, named after the document ID. Browsers only get them through the API.
- Documents live for one day (UTC). A scheduled job deletes the results and files of earlier days every night, whether or not anyone uses the app. It looks at the files first and only wakes the database when there is something to delete. The files go last, so a run that failed is finished by the next one.
- The app signs in to every Azure service as one identity: the developer's own locally, a managed identity in Azure. There are no keys.
- The API can serve the built screens, so the hosted app has one address and one login.
- In Azure, the platform checks the Microsoft login before a request reaches the app. The app has no login code.
- A static welcome page on GitHub Pages is the only public part. It explains the app and links to the login. It never calls the API, so visitors can't cause AI costs or wake the app.
- Environment values are read through one backend settings module and one frontend environment module.
- Processing sends one JSON line per step, so the screen shows real progress.
- What the AI read is never changed. Corrections and decisions are saved next to it.
- Checks are calculated when a document is opened and again before it is approved. An error blocks approval, a warning doesn't.
- A person approves, rejects, or requests a supplier correction after seeing evidence and uncertainty.
- Fixed rules decide which problems a supplier can fix. AI drafts the email on request, and a person copies and sends it. The app never does.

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
