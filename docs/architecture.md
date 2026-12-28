# Starter project architecture

This page describes the starter project: a small local full-stack application built from the [client brief](client-brief.md). [The build-along guide](build-along.md) records what exists so far. Plans to expand the project beyond the starter will have their own documentation.

## Boundaries

- Provider adapters normalize Azure responses before data reaches the domain.
- Two AI services read each document independently. Document Intelligence is primary, and Azure OpenAI only fills values it missed. Disagreements are shown to the reviewer.
- Deterministic invoice and receipt rules remain separate from model extraction.
- Routes own HTTP concerns, a service owns orchestration, and a repository owns Azure SQL access.
- Results are stored in Azure SQL as one row per document. The original files stay in `backend/data/documents/` on the local disk, named after the document ID.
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
    rules --> db[(Azure SQL)]
    db --> ui
    ui -->|corrections, decision, or email request| api
```
