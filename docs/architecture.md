# Architecture

This page describes the application built from the [client brief](client-brief.md). It runs on a developer's computer, and in Azure Container Apps for invited people.

## Boundaries

- Provider adapters normalize Azure responses before data reaches the domain.
- Two AI services read each document independently. Document Intelligence is primary, and Azure OpenAI only fills values it missed. Disagreements are shown to the reviewer.
- Deterministic invoice and receipt rules remain separate from model extraction.
- Routes own HTTP concerns, a service owns orchestration, and a repository owns Azure SQL access.
- Results are stored in Azure SQL as one row per document. The original files are in a private Azure Blob Storage container, named after the document ID. Browsers only get them through the API.
- The app signs in to every Azure service as one identity: the developer's own locally, a managed identity in Azure. There are no keys.
- The API can serve the built screens, so the hosted app has one address and one login.
- In Azure, the platform checks the Microsoft login before a request reaches the app. The app has no login code.
- Environment values are read through one backend settings module and one frontend environment module.
- Processing sends one JSON line per step, so the screen shows real progress.
- What the AI read is never changed. Corrections and decisions are saved next to it.
- Checks are calculated when a document is opened and again before it is approved. An error blocks approval, a warning doesn't.
- A person approves, rejects, or requests a supplier correction after seeing evidence and uncertainty.
- Fixed rules decide which problems a supplier can fix. AI drafts the email on request, and a person copies and sends it. The app never does.

## Flow

```mermaid
flowchart LR
    user[Finance administrator] --> ui[React review UI]
    ui --> api[FastAPI]
    api --> providers[Azure provider adapters]
    providers --> readings[Two independent readings]
    readings --> merged[Merged document data]
    merged --> rules[Deterministic finance rules]
    api --> blob[(Blob Storage)]
    rules --> db[(Azure SQL)]
    db --> ui
    ui -->|corrections, decision, or email request| api
```
