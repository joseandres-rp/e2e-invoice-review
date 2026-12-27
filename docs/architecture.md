# Target architecture

Invoice Review is being built as a small local full-stack application. This page describes the target; [the build-along guide](build-along.md) records what exists so far.

## Intended boundaries

- Provider adapters normalize Azure responses before data reaches the domain.
- Deterministic invoice and receipt rules remain separate from model extraction.
- Routes own HTTP concerns, a service owns orchestration, and a repository owns Azure SQL access.
- Results are stored in Azure SQL as one row per document. The original files stay in `backend/data/documents/` on the local disk, named after the document ID.
- Environment values are read through one backend settings module and one frontend environment module.
- A person approves, rejects, or requests a supplier correction after seeing evidence and uncertainty.

## Target flow

```mermaid
flowchart LR
    user[Finance administrator] --> ui[React review UI]
    ui --> api[FastAPI]
    api --> providers[Azure provider adapters]
    providers --> normalized[Normalized document data]
    normalized --> rules[Deterministic finance rules]
    rules --> db[(Azure SQL)]
    db --> ui
```

## Starter checkpoint

The backend exposes `GET /health`, the frontend renders the starter screen, the fictional corpus is available under `samples/`, and no completed review workflow exists on `main`.
