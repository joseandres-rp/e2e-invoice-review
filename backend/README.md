# Invoice Review backend

A FastAPI service that processes invoices and receipts and saves each review. See the [main README](../README.md) to install and run it.

## API

With the backend running, `http://localhost:8000/docs` shows every endpoint with its fields and lets you try it.

| Method | Address | What it does |
| --- | --- | --- |
| `POST` | `/api/documents/process` | Process and save a file, reporting each step live |
| `GET` | `/api/documents` | List the latest documents |
| `GET` | `/api/documents/{document_id}` | Return one document |
| `GET` | `/api/documents/{document_id}/file` | Return the original file |
| `PUT` | `/api/documents/{document_id}/review` | Save corrected values and the ledger account |
| `POST` | `/api/documents/{document_id}/approve` | Approve, unless an error remains |
| `POST` | `/api/documents/{document_id}/reject` | Reject, with a reason |
| `POST` | `/api/documents/{document_id}/reopen` | Undo a decision |
| `POST` | `/api/documents/{document_id}/correction-email` | Draft an email to the supplier. Nothing is sent |
| `DELETE` | `/api/documents/{document_id}` | Delete the result and the file |
| `GET` | `/api/ledger-accounts` | List the ledger accounts |
| `GET` | `/health` | Show that the app is running |

Every endpoint is in [app/api](app/api), one file per address: [documents.py](app/api/documents.py), [ledger_accounts.py](app/api/ledger_accounts.py), and [health.py](app/api/health.py). [router.py](app/api/router.py) brings them together.

An error always looks like `{"code": "...", "message": "..."}`. [errors.py](app/errors.py) lists them all.

The service has no login of its own. In Azure, the platform checks the login first.

## How a request flows

```mermaid
flowchart LR
    api["api/<br>HTTP"] --> service["documents/service.py<br>workflow"]
    service --> pipeline["pipelines/<br>processing steps"]
    service --> review["documents/review, validation<br>corrections and rules"]
    service --> database["documents/database<br>results"]
    service --> files["documents/files<br>original files"]
    service --> email["correction_email/<br>email draft"]
    pipeline --> review
    pipeline --> azure["services/<br>Azure"]
    database --> azure
    files --> azure
    email --> azure
```

Where to look:

| To change | Open |
| --- | --- |
| An endpoint | `app/api/` |
| A finance rule | `app/documents/validation/` |
| The values a reviewer can correct | `app/documents/review/fields.py` |
| The table or a query | `app/documents/database/` |
| When documents are deleted | `app/documents/cleanup.py` |
| The processing steps | `app/pipelines/steps/` |
| The instructions of an AI agent | `app/pipelines/` or `app/correction_email/draft.py` |
| The ledger accounts | `app/accounting/catalog.py` |

## Nightly deletion

[cleanup.py](app/documents/cleanup.py) deletes the results and files of earlier days (UTC). In Azure, a scheduled job runs it every night. To run it yourself, from this folder:

```bash
uv run --locked --no-sync python -m app.documents.cleanup
```

It uses the database and storage in your `.env`, and can't be undone in the app.

## Tests

```bash
uv run --locked --no-sync pytest
```

The tests cover the finance rules, merging, mapping, the workflow, the API, and how the app handles answers and errors from Azure. They use fakes, so they are free and need no `.env`. They don't cover the SQL queries or how good the AI answers are.

## Scripts

Run them from this folder. Both can safely run again:

| Command | What it does |
| --- | --- |
| `uv run --locked --no-sync python -m scripts.create_tables` | Creates the database table |
| `uv run --locked --no-sync python -m scripts.publish_agents` | Publishes the agents that changed |
