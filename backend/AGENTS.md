# Backend agent instructions

Read [../AGENTS.md](../AGENTS.md) first. The root file contains the project-wide product boundaries, dependency policy, and verification policy. This file adds backend-specific conventions.

## Stack

- Python 3.12 or newer.
- `uv` for dependency and project management.
- FastAPI and uvicorn for the HTTP service.
- Pydantic v2 and pydantic-settings for typed boundaries and provider settings.
- `mssql-python`, Microsoft's driver, with plain SQL for Azure SQL Database.
- Azure AI Document Intelligence, Foundry agents through the OpenAI SDK, and Azure Blob Storage behind provider adapters.
- `python-stdnum` for EU VAT ID formats and checksums.
- Ruff for linting, imports, and formatting.
- pytest for unit tests.

The stack is locked unless a change is explicitly approved.

## Layout

```text
backend/
├── app/
│   ├── main.py              # Creates the app, its services, and serves the built screens
│   ├── config.py            # Settings and fixed application configuration
│   ├── errors.py            # Every error the API can explain, with its status code
│   ├── api/                 # Every HTTP endpoint. Start at router.py
│   ├── documents/           # The document workflow. Start at service.py
│   │   ├── service.py       # Process, review, decide, and delete
│   │   ├── cleanup.py       # Deletes the documents of earlier days, every night
│   │   ├── response.py      # What the API returns for one document
│   │   ├── events.py        # The live progress messages
│   │   ├── review/          # Values a reviewer can correct, and merging both AI readings
│   │   ├── validation/      # Northstar's rules
│   │   ├── database/        # Stored records, all SQL, and the table
│   │   └── files/           # Checks and stores the original PDF or image
│   ├── pipelines/           # Processing steps, AI instructions, and their typed answers
│   ├── correction_email/    # Which problems a supplier can fix, and the email draft
│   ├── accounting/          # Fixed ledger accounts
│   ├── schemas/             # Invoice, receipt, and their shared shape
│   └── services/            # Azure adapters; SDK types stop here
├── scripts/                 # create_tables.py and publish_agents.py
├── tests/                   # Unit tests. Start at examples.py
├── pyproject.toml
└── uv.lock
```

- Put a model next to the code that owns it. Do not collect models in one shared file.
- Request bodies belong to their endpoint in `api/`. Nothing outside `api/` and `main.py` imports from `api/`.
- Import from the file that defines a name. Do not re-export.
- Do not create empty architectural layers.

## Boundaries and code style

- Endpoints in `app/api/` own HTTP parsing, request bodies, and error responses. Give each one a docstring, because `/docs` shows it. Update the table in `README.md` when an endpoint changes.
- Services orchestrate the user workflow and depend on explicit interfaces.
- Repositories own `mssql-python` and all SQL. Always pass values as query parameters, never by building SQL text. Change the table in `app/documents/database/schema.sql`, which must stay safe to run again.
- Connections come from `app/services/azure_sql.py`, one per operation. They sign in with Microsoft Entra; never add a SQL password. Keep connection pooling off, or the database never sleeps.
- Every service signs in with the shared credential from `app/services/azure_credential.py`. Never add an API key, account key, or connection string.
- Original files go through `app/documents/files/storage.py`. Never write them to the local disk or link to them directly.
- Provider adapters are the only modules allowed to expose third-party SDK types. The one exception is Document Intelligence, whose fields are read by the `mapping.py` files in `app/schemas/`.
- Deterministic validation and reconciliation remain separate from AI extraction or generation.
- Keep public functions typed and modules focused. Prefer dataclasses, enums, `pathlib`, and other standard-library capabilities over helper packages.
- Validate files, HTTP input, provider output, and database writes at their boundaries. Do not repeatedly validate trusted internal calls.
- Document Intelligence, Blob Storage, and `mssql-python` are synchronous. Use normal FastAPI `def` handlers for synchronous request paths instead of blocking an async event loop.
- The nightly cleanup is the only background work. Do not add auth, queues, other workers, caching, analytics, or accounting integrations unless the user story changes.

## Configuration

- `app/config.py` is the only backend configuration boundary.
- Provider endpoints and deployments are read through its Pydantic `Settings` model.
- Northstar's fixed policy belongs in its constants, not in environment variables.
- Never call `os.getenv`, read `os.environ`, or call `load_dotenv` in application modules or scripts.
- Fail clearly when required provider configuration is absent. Do not hide configuration failures behind silent fallbacks.
- Never commit `.env`, Azure keys, uploaded documents, database exports, or generated runtime data.

## Dependencies

- Never add a dependency without explicit approval.
- Use exact direct versions and commit `uv.lock` with every approved dependency change.
- Keep `add-bounds = "exact"` and `exclude-newer = "7 days"` under `[tool.uv]`.
- Install with `uv sync --locked`.
- Commands that must use the existing environment run through `uv run --locked --no-sync`.
- Prefer a small local function when a dependency would only replace a few clear standard-library lines.

## Verification

Keep these checks green. The pull request pipeline runs them too:

```bash
uv sync --locked
uv run --locked --no-sync ruff check .
uv run --locked --no-sync ruff format --check .
uv run --locked --no-sync pytest
```

Processing documents consumes paid or limited Azure capacity. State the expected calls and cost before doing it. Complete verification also includes a clean startup and the manual end-to-end workflow.

### Tests

- `tests/conftest.py` replaces every address and blocks the network, so a test can't reach Azure.
- Start from the correct invoice and receipt in `tests/examples.py`, and change only the value the test is about.
- Name a test after the behavior it protects, such as `test_primary_reading_is_never_replaced`.
- Test through public functions. Replacing a service's client with a fake is the exception.
- Run async code with `asyncio.run`. Do not add a pytest plugin for it.
- Write a small fake instead of using a mocking library.
