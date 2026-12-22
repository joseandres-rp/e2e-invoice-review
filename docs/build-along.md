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

`OpenAIService` connects to the configured Azure OpenAI deployment through the Responses API. `create_response()` returns plain text, and pipelines use its `model`.

### Why

Document review, GL suggestions, and correction emails all need the model. One service keeps the connection setup in a single file; each task gets its own pipeline.

### Important locations

- `backend/app/config.py`: now also requires `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_DEPLOYMENT`, and `AZURE_OPENAI_API_KEY` in `backend/.env`
- `backend/app/services/azure_openai.py`: `OpenAIService`, with `model` and `create_response()`
- `playground/generate_sample_response.py`: sends one sample prompt through the service

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app ../playground
cd ..
uv run --project backend --locked --no-sync python playground/generate_sample_response.py
```

The last command makes one live Azure OpenAI call.

### What you should observe

- `generate_sample_response.py` prints a short answer naming Paris.

### Checkpoint

- [ ] Backend lint passes.
- [ ] The live call returns text.

## Slice: document classification

### Outcome

The classification pipeline takes a PDF, PNG, or JPEG and returns `invoice`, `receipt`, or `other`, with a short reason.

### Why

Document Intelligence has separate invoice and receipt models and no prebuilt classifier, so the app must know the document type before extraction. Azure OpenAI can decide this without training data. `docs/improvements.md` records when a trained classifier would be a better choice.

The pipeline is a Pydantic AI `Agent` with `NativeOutput`, so Azure OpenAI must answer in the strict JSON schema of a Pydantic model. `pydantic-ai-slim[openai]==2.31.1` earns its place by handling file input, strict schemas, and validation that each pipeline would otherwise repeat.

The OpenAI calls are async: use them with `await` in `async def` handlers. Sharing one service between threads through `run_sync` hangs. Document Intelligence stays synchronous, so run it with `asyncio.to_thread()` when both are used in one async handler.

### Important locations

- `backend/app/pipelines/document_classification.py`: instructions, output model, agent, and `classify_document()`
- `backend/app/services/azure_openai.py`: only the connection to Azure OpenAI
- `playground/classify_samples.py`: classifies the whole corpus and compares it with the manifest
- `docs/improvements.md`: ideas for later

### Commands

```bash
cd backend
uv sync --locked
uv run --locked --no-sync ruff check app ../playground
cd ..
uv run --project backend --locked --no-sync python playground/classify_samples.py
```

`classify_samples.py` makes 13 live Azure OpenAI calls on fictional samples.

### What you should observe

- The script ends with `13/13 correct`. With only one receipt in the corpus, this is weak evidence for receipts.

### Checkpoint

- [ ] Backend lint passes.
- [ ] Every sample gets its manifest document type.

## Slice: classify, then extract

### Outcome

`process_document()` classifies a file and runs the matching Document Intelligence model. It returns the classification with an `Invoice`, a `Receipt`, or `None` for anything else.

### Why

The rest of the app can hand over any uploaded file without knowing its type. Documents that are neither invoices nor receipts stop here, so they cost no extraction call and can go to a person.

### Important locations

- `backend/app/pipelines/document_processing.py`: `process_document()` and `ProcessedDocument`
- `playground/process_samples.py`: runs four samples end to end

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app ../playground
cd ..
uv run --project backend --locked --no-sync python playground/process_samples.py
```

`process_samples.py` makes 4 Azure OpenAI calls and 4 Document Intelligence calls on fictional samples.

### What you should observe

- Three samples print invoice details and the fuel receipt prints receipt details.

### Checkpoint

- [ ] Backend lint passes.
- [ ] Each sample is extracted with the model that matches its type.

Continue with the [online tutorial](https://learn.datalumina.com/docs/invoice-review).
