# Build-along guide

The complete guided build lives at <https://learn.datalumina.com/docs/invoice-review>. This local guide records the first checkpoint represented by the `main` branch.

## Starter outcome

The repository installs reproducibly, starts a minimal FastAPI service and React interface, and includes the business brief plus fictional source documents.

## Why this boundary exists

The starter removes the completed workflow while preserving every prerequisite needed to build it. You begin with the user, the source documents, and explicit service boundaries instead of reverse-engineering a finished application.

## Commands

```bash
cd backend
uv sync --locked

cd ../frontend
pnpm install --frozen-lockfile

cd ..
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
./scripts/dev.sh --check
./scripts/dev.sh
```

## Important locations

- `docs/client-brief.md`: the recurring finance problem and definition of done
- `docs/architecture.md`: the intended boundaries and data flow
- `samples/`: the fictional evaluation corpus and manifest
- `backend/app/main.py`: the initial API boundary
- `frontend/src/App.tsx`: the initial interface boundary

## What you should observe

- `GET http://localhost:8000/health` returns `{"status":"ok"}`.
- `http://localhost:5173` shows the Invoice Review starter screen.
- No Azure request occurs at this checkpoint.

## Checkpoint

- [ ] Locked backend and frontend installs succeed.
- [ ] Backend lint passes.
- [ ] Frontend type-check, lint, and production build pass.
- [ ] `./scripts/dev.sh --check` reports that Invoice Review is ready to start.
- [ ] The health endpoint and starter screen load locally.

## Slice: invoice and receipt schemas

### Outcome

Document Intelligence results are mapped into the app's own Pydantic models, `Invoice` and `Receipt`, instead of Azure's `AnalyzeResult`.

### Why

The rest of the backend (validation, merge, review UI) should never depend on Azure SDK types. Every extracted field keeps its value, confidence, and source text, so later slices can warn on confidence below 0.80 and show provenance.

### Important locations

- `backend/app/config.py`: settings, read from `backend/.env`
- `backend/app/schemas/common.py`: shared models `ExtractedField[T]`, `Money`, `Address`, `TaxDetail`
- `backend/app/schemas/common_mapping.py`: shared readers that turn Azure fields into those types
- `backend/app/schemas/invoice/model.py` and `mapping.py`: the `Invoice` model and its `to_invoice()` mapping
- `backend/app/schemas/receipt/model.py` and `mapping.py`: the `Receipt` model and its `to_receipt()` mapping
- `backend/app/services/azure_document_intelligence.py`: calls Azure; `analyze_invoice()` and `analyze_receipt()` return the schemas
- `playground/map_samples.py`: the mapping experiment

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app ../playground
uv run --locked --no-sync ruff format --check app ../playground
cd ..
uv run --project backend --locked --no-sync python playground/analyze_sample_invoice.py
uv run --project backend --locked --no-sync python playground/map_samples.py
```

`map_samples.py` makes 5 live Azure analyze calls on fictional samples: an English, German, scanned French, and two-page invoice, plus the Dutch fuel receipt.

### What you should observe

- `analyze_sample_invoice.py` prints the mapped `Invoice` as JSON.
- `map_samples.py` prints one table per document comparing manifest values with extracted values and confidence. All invoice fields match; vendor names on some layouts have confidence below 0.80.
- The receipt is typed `Fuel&Energy.Gas`. Its merchant name comes back as printed (`NORTH SEA FUEL B.V.`), so it does not match the manifest's casing. Normalization is left for later.

### Checkpoint

- [ ] Backend lint and format checks pass.
- [ ] Both playground scripts run against the configured Azure resource.
- [ ] Azure SDK types are imported only by the service and the mapping files; the model files stay plain Pydantic.

## Slice: Azure OpenAI service

### Outcome

`OpenAIService` sends a prompt to the configured Azure OpenAI deployment through the Responses API and returns plain text.

### Why

Document review, GL suggestions, and correction emails all need the model. One service keeps the client setup and OpenAI SDK types in a single file, the same shape as the Document Intelligence service.

### Important locations

- `backend/app/config.py`: now also requires `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT`, and `AZURE_OPENAI_API_KEY` in `backend/.env`
- `backend/app/services/azure_openai.py`: `OpenAIService.generate_text()`

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app
uv run --locked --no-sync python -c "from app.services.azure_openai import OpenAIService; print(OpenAIService().generate_text('What is the capital of France?'))"
```

The last command makes one live Azure OpenAI call.

### What you should observe

- The command prints a short answer naming Paris.

### Checkpoint

- [ ] Backend lint passes.
- [ ] The live call returns text.

Continue with the [online tutorial](https://learn.datalumina.com/docs/invoice-review).
