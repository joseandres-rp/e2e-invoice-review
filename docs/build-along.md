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

## Slice: chained document pipeline

### Outcome

One call takes a file through four steps: classify, extract, normalize, and validate. Invoices and receipts both end as a `FinancialDocument` with a list of check results.

```python
DOCUMENT_PIPELINE = Pipeline(classify, extract, normalize, validate)
```

### Why

Each step is a small async function that takes the state and returns an updated copy, so steps are easy to read, add, and reorder. The flow is a straight line, so a short local class is enough and no graph library is needed.

- **classify** decides the type. Anything that is not an invoice or a receipt stops here and costs no extraction call.
- **extract** calls `prebuilt-invoice` or `prebuilt-receipt` and fills the `Invoice` or `Receipt` model, with confidence and source text.
- **normalize** copies the values into one shared shape, so later code does not need to know the document type. Nothing is guessed.
- **validate** checks EU VAT ID format and checksum offline, and that subtotal plus VAT equals the total within EUR 0.01. A value that was not extracted gives `not_checked`, never `passed`. A valid VAT ID is not proof of registration.

### Important locations

- `backend/app/pipelines/pipeline.py`: the reusable `Pipeline` class
- `backend/app/pipelines/document_processing.py`: `process_document()` (the steps later move to `steps/`)
- `backend/app/schemas/financial_document/`: the shared model and its mappings
- `backend/app/invoices/validation.py`: the pure validation rules
- `playground/process_samples.py`: runs the corpus and compares it with the manifest

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app ../playground
cd ..
uv run --project backend --locked --no-sync python playground/process_samples.py
```

`process_samples.py` makes 26 Azure OpenAI calls (13 for this slice, 13 for the ledger step below) and 13 Document Intelligence calls on fictional samples.

### What you should observe

- Sample 06 fails the vendor VAT ID check and sample 08 fails the total check. No other check fails.
- Sample 05 and the receipt have no vendor VAT ID, so that check is `not_checked`.
- Three values differ from the manifest: the purchase order in sample 05 is not extracted, the vendor VAT ID in sample 09 contains a space, and the receipt's merchant name is in capitals.

### Checkpoint

- [ ] Backend lint passes.
- [ ] All 13 samples reach a `FinancialDocument`.
- [ ] Only samples 06 and 08 have a failed check.

## Slice: general ledger suggestion

### Outcome

Every invoice and receipt gets one suggested general ledger account from a fixed list of 10, with a short reason.

```python
DOCUMENT_PIPELINE = Pipeline(classify, extract, normalize, validate, assign_ledger)
```

### Why

The step follows the classification pattern: a Pydantic AI agent with strict structured output, so the model can only answer with a code from the catalog. The account name comes from the catalog and not from the model. Only the document type, supplier name, line items, currency, and total are sent. Account `4900` lets the model say that nothing fits instead of guessing. The result is a suggestion: a person stays responsible for the final account.

### Important locations

- `backend/app/accounting/catalog.py`: the 10 fictional accounts
- `backend/app/pipelines/ledger_classification.py`: instructions, output model, agent, and `classify_ledger()`
- `backend/app/pipelines/steps/ledger.py`: the pipeline step, after the next slice
- `playground/run_pipeline.py`: shows all five steps for one document

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app ../playground
cd ..
uv run --project backend --locked --no-sync python playground/run_pipeline.py
uv run --project backend --locked --no-sync python playground/process_samples.py
```

`run_pipeline.py` makes 2 Azure OpenAI calls and 1 Document Intelligence call for an invoice or receipt.

### What you should observe

- `run_pipeline.py` suggests `4040 Safety and inspections` for sample 08, even though its total check fails.
- The fuel receipt gets `4200 Vehicle fuel`.
- Most sample line items are generic, so the supplier name decides. The instructions say this explicitly: without that rule, the same invoice switched between `4020` and `4900` from run to run.

### Checkpoint

- [ ] Backend lint passes.
- [ ] Every invoice and receipt has an account from the catalog.
- [ ] A document classified as `other` has no ledger result.

## Slice: steps as classes

### Outcome

Each pipeline step is a class in its own file, and one list sets which steps run and in what order. `document_processing.py` no longer changes when a step is added or removed.

```python
STEPS = [ClassifyStep, ExtractStep, NormalizeStep, ValidateStep, LedgerStep]
```

### Why

Adding a step used to mean five edits in one file. Now results are stored per step class, so a step reads what it needs with `context.get(NormalizeStep)` and there are no shared fields to extend. The list is explicit instead of discovered automatically, because order matters and most steps cost an Azure call.

**Add a step:** write its class in `steps/`, then add it to `STEPS`.

```python
class LedgerStep(Step[LedgerClassification]):
    name = "ledger"
    requires = (NormalizeStep,)

    async def run(self, context: PipelineContext) -> LedgerClassification:
        return await classify_ledger(context.get(NormalizeStep), context.openai)
```

**Remove a step:** take it off `STEPS`. Delete the file only if it is no longer needed.

### Important locations

- `backend/app/pipelines/steps/`: one file per step, and `STEPS` in `__init__.py`
- `backend/app/pipelines/pipeline.py`: `Step`, `PipelineContext`, `StepResults`, and `Pipeline`
- `backend/app/pipelines/document_processing.py`: `process_document()`, which returns `StepResults`

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app ../playground
cd ..
uv run --project backend --locked --no-sync python playground/run_pipeline.py
```

### What you should observe

- The script prints one numbered section per step, named after the step.
- Taking `LedgerStep` off `STEPS` removes its section, and nothing else needs to change.
- Taking `NormalizeStep` off `STEPS` stops the app at startup, before any Azure call: `Step 'validate' needs these steps before it: ['normalize'].`

### Checkpoint

- [ ] Backend lint passes.
- [ ] All five steps still run for an invoice.
- [ ] A step can be added or removed without editing `document_processing.py`.

## Slice: HTTP API

### Outcome

The frontend can run the whole pipeline over HTTP.

| Method and path | Purpose |
|---|---|
| `GET /health` | Check that the server is running |
| `POST /api/documents/process` | Send one PDF, PNG, or JPEG as form field `file` and get the full result |
| `GET /api/ledger-accounts` | List the 10 accounts a reviewer can choose from |

Nothing is stored yet.

### Why

- **A written-out response.** `DocumentResponse` names every field, so renaming a pipeline step cannot silently change what the frontend receives. A new step appears in the API only when a field is added for it.
- **Check before paying.** Size and file type are checked before any Azure call. The type comes from the first bytes of the file, because a name or declared type can be wrong.
- **One error shape.** Every expected failure returns `{"code": "...", "message": "..."}`. The services turn Azure errors into our own, and the client never sees provider details.
- **A failed check is not an error.** An invoice with a wrong total returns status 200 with a failed check. So does a document classified as `other`, with empty results.

| Status | Code | When |
|---|---|---|
| 413 | `file_too_large` | Over 4 MB |
| 415 | `unsupported_file_type` | Not a PDF, PNG, or JPEG |
| 422 | `invalid_request` | No file, or an empty file |
| 422 | `document_blocked` | Azure's content filter refused it |
| 422 | `document_unreadable` | The file is damaged, or no document was found |
| 502 | `provider_error` | Any other Azure failure |

There is no login, and every upload costs Azure calls, so keep the server on your own machine.

### Important locations

- `backend/app/main.py`: the app, shared services, CORS, and error responses
- `backend/app/invoices/routes.py`: the upload endpoint and `DocumentResponse`
- `backend/app/invoices/upload.py`: size and file type checks
- `backend/app/accounting/routes.py`: the account list
- `backend/app/errors.py`: every error code, status, and message

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app
uv run --locked --no-sync uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, from the repository root:

```bash
curl -F "file=@samples/generated/08-en-total-mismatch.pdf" http://localhost:8000/api/documents/process
```

In Windows PowerShell, type `curl.exe` instead of `curl`. You can also upload a file at `http://localhost:8000/docs`.

### What you should observe

- After about 10 seconds, sample 08 returns `"account":"4040"` and a failed check with `invoice_total_mismatch`.
- Uploading a text file renamed to `.pdf` returns 415 immediately.
- Amounts are strings, such as `"125.0"`, so no precision is lost in JavaScript.

### Checkpoint

- [ ] Backend lint passes.
- [ ] `/health` returns `{"status":"ok"}`.
- [ ] An invoice and a receipt both return a full result.
- [ ] A damaged file returns `document_unreadable`, not a server error.

## Slice: upload screen

### Outcome

A person can choose or drop a file in the browser, process it, and see a short summary: type, supplier, number, date, total, checks, and the suggested ledger account.

### Why

- **Nothing is sent until the button is clicked.** Every upload costs Azure calls, so choosing the wrong file must be free.
- **One reducer describes every screen.** The app is always in one of four states: welcome, selected, processing, or done. Impossible mixes, such as a result next to a spinner, cannot happen.
- **The welcome screen explains the app in three steps.** It separates what AI does (reading) from what fixed rules do (checking), and promises only what is already built.
- **Files are checked twice.** The browser check gives a fast answer. The backend check is the one that counts.
- **shadcn/ui copies its components into the project**, so they can be read and changed. After setup, its `eject` command replaced the `shadcn` package with the one stylesheet we needed from it.

### Important locations

- `frontend/src/App.tsx`: the four states and the steps between them
- `frontend/src/lib/api.ts`: the only place that calls the backend
- `frontend/src/lib/types.ts`: the parts of the API response the app uses
- `frontend/src/lib/env.ts`: the only place that reads environment values
- `frontend/src/components/`: the three-step explanation, the file area, the selected file, and the summary
- `frontend/src/components/ui/`: components generated by shadcn/ui

### Commands

The components were added once with these commands. You do not need to run them again:

```bash
pnpm dlx shadcn@latest init -t vite -b base -p nova -y --no-monorepo
pnpm dlx shadcn@latest add button card alert badge spinner -y
pnpm dlx shadcn@latest eject -y
```

Check the frontend:

```bash
cd frontend
cp .env.example .env
pnpm install --frozen-lockfile
pnpm exec tsc -b --pretty false
pnpm lint
pnpm build
```

Run the app with each server in its own terminal, from the repository root:

```bash
uv run --directory backend --locked --no-sync uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```bash
cd frontend
pnpm run dev
```

### What you should observe

- `samples/generated/08-en-total-mismatch.pdf` shows a total of €125.00 and a failed invoice total check.
- `samples/generated/13-nl-fuel-receipt.png` shows a receipt of €60.50.
- The three steps show on the welcome screen and disappear once a file is chosen.
- A text file is refused immediately, without a request.
- With the backend stopped, the app says it can't reach the server and keeps the file, so you can try again.

### Checkpoint

- [ ] Frontend type-check, lint, and production build pass.
- [ ] An invoice and a receipt both show a summary.
- [ ] The whole flow works with only the keyboard.

## Slice: Azure SQL infrastructure

### Outcome

The database for saved reviews is described in Bicep and can be deployed by hand or by GitHub Actions. This project uses Azure SQL Database on the free offer instead of the tutorial's SQLite. The backend does not use it yet.

### Why

- **Infrastructure as code.** The database can be reviewed, repeated, and rebuilt from files instead of portal clicks.
- **No passwords.** The server accepts Microsoft Entra sign-in only, and GitHub signs in with OpenID Connect.
- **No surprise bill.** The database pauses when the free monthly allowance runs out.
- **A person approves every deployment.** The pipeline shows a preview, then waits.
- **Readable history.** Every pipeline step says what it does, and every Azure deployment is named after its workflow run.
- **Narrow access.** GitHub gets two SQL roles on one resource group. Pull requests get no Azure access at all.
- **No public website yet.** The app has no login, so anyone who found it could use up the Azure quota.

### Important locations

- `infrastructure/main.bicep` and `infrastructure/main.parameters.json`: the entry point and its values
- `infrastructure/modules/sql.bicep`: the server and the database
- `infrastructure/bicepconfig.json`: linter rules that block a mistake
- `infrastructure/AGENTS.md`: conventions for changing any of this
- `.github/workflows/infrastructure-check.yml` and `infrastructure-deploy.yml`: the pipelines

### Commands

```bash
az bicep install
az bicep lint --file infrastructure/main.bicep
```

Follow [the infrastructure guide](../infrastructure/README.md) to preview, deploy, and connect GitHub.

### What you should observe

- Lint prints nothing.
- The preview shows two resources to create, and ignores the others in the group.
- On `main`, the pipeline stops after the preview until someone approves it.
- In Azure, the deployments are named `infra-invoice-review-sandbox-<run number>`, with `-sql` added for the SQL module.
- After deploying, the free offer check returns `true` and `AutoPause`.

### Checkpoint

- [ ] Lint passes without warnings.
- [ ] The preview changes and deletes nothing.
- [ ] The database is on the free offer.
- [ ] The `sandbox` environment requires a reviewer and allows only `main`.
- [ ] The deployment workflow waits for approval, then succeeds.

## Slice: save, preview, and history

### Outcome

The chosen file is shown before it is processed. Every processed document is saved in Azure SQL with its original file on the local disk. A history lists the saved documents, opens them without new AI calls, and deletes them after a confirmation.

### Why

- **One table.** A result is always saved and opened as a whole, so the complete response is stored as JSON. The few values the list needs are also normal columns.
- **The database is checked first.** It sleeps when idle and takes up to a minute to wake. Checking it before the AI calls means an unreachable database never wastes paid work.
- **No connection pool.** We measured that the driver's pooled connections stay open when idle. The database would never sleep and would use up its free allowance. Opening a new connection each time was just as fast here, under a second.
- **Nothing half-saved.** If processing or saving fails, the stored file is removed.
- **File names from users are never used as paths.** Files on disk are named after the document ID.
- **No database password.** The backend uses your `az login`.
- **`mssql-python` with plain SQL** replaces SQLAlchemy. With five short queries, an object mapper would add more than it saves.

### Important locations

- `backend/app/invoices/schema.sql`: the table and its rules
- `backend/app/services/azure_sql.py`: connections, sign-in, and waiting for the database to wake
- `backend/app/invoices/repository.py`: all SQL
- `backend/app/invoices/service.py`: the workflow, including clean-up after a failure
- `backend/app/invoices/routes.py`: process, list, open, download, and delete
- `frontend/src/components/DocumentPreview.tsx`: the file preview
- `frontend/src/components/HistoryList.tsx`: the history

### Commands

Allow your computer through the firewall first, as described in [the infrastructure guide](../infrastructure/README.md). Add `AZURE_SQL_SERVER` and `AZURE_SQL_DATABASE` to `backend/.env`, then:

```bash
az login
cd backend
uv sync --locked
uv run --locked --no-sync python -m scripts.create_tables
uv run --locked --no-sync ruff check app scripts
```

The delete dialog was added once with `pnpm dlx shadcn@latest add alert-dialog`.

### What you should observe

- Choosing a PDF or an image shows it beside the **Process document** button, before anything is sent.
- After processing, the document is in the history, also after reloading the page.
- Opening it from the history is quick and makes no AI calls.
- Deleting it removes the row and the file in `backend/data/documents/`.
- Running `create_tables` again changes nothing.

### Checkpoint

- [ ] An invoice and a receipt can be previewed, processed, and found again in the history.
- [ ] Deleting asks for confirmation and removes the file.
- [ ] With the database unreachable, processing stops before any AI call.

## Slice: live progress, review, and approval

### Outcome

While a document is processed, the screen shows each real step. Afterwards a person corrects the values, confirms the ledger account, and approves or rejects. Every rule from the client brief is checked, and an error blocks approval.

### Why

- **The progress is real, not a timer.** The backend sends one line of JSON when each step starts. The names come from the pipeline, so adding a step changes the screen without touching the frontend.
- **Errors block, warnings inform.** A missing purchase order or an unclear scan needs attention, but the client still wants to be able to approve it.
- **What the AI read never changes.** Corrections are stored separately, so the screen can show the original value next to the corrected one.
- **Checks are calculated each time.** Whether an invoice is a duplicate depends on the other documents, so an old answer can be wrong. The server checks again before it approves.
- **Rejected invoices don't count as duplicates.** A supplier can send a corrected invoice with the same number.
- **Two open tabs can't overwrite each other's decision.** A decision is only saved if the document still has the status it depends on.
- **Confidence is measured for the whole document.** We first used the confidence of each value. Document Intelligence read the supplier names correctly on clean samples, but scored them as low as 0.33, so nearly every invoice got a warning.

### Important locations

- `backend/app/invoices/validation.py`: every rule, as pure functions
- `backend/app/invoices/review.py`: applies corrections and lists what changed
- `backend/app/invoices/service.py`: progress events and decisions
- `backend/app/invoices/schema.sql`: the new columns, added only if missing
- `backend/app/pipelines/pipeline.py`: `stream()` and the step labels
- `frontend/src/components/ProcessingSteps.tsx`: the live steps
- `frontend/src/components/DocumentReview.tsx`: the review screen, made of `CheckList`, `ReviewForm`, and `ReviewDecision`

### Commands

```bash
cd backend
uv run --locked --no-sync python -m scripts.create_tables
uv run --locked --no-sync ruff check app scripts
cd ../frontend
pnpm lint
pnpm build
```

`create_tables` adds the new columns and keeps the documents you already saved. The form fields were added once with `pnpm dlx shadcn@latest add input label native-select textarea`.

### What you should observe

- Steps are ticked off one at a time. Extracting takes the longest. A quote skips the steps it doesn't need.
- Sample 08 can't be approved until its total is corrected to 121.00. The original 125.00 stays visible.
- Sample 10 is reported as a duplicate of sample 03, until 03 is rejected.
- Sample 05 also warns about its purchase order. It is printed on the invoice, but Document Intelligence misses it.
- Rejecting needs a reason. A decided document is read-only until it is reopened.

### Checkpoint

- [ ] The samples report the issues listed in `samples/manifest.json`, apart from the extra warning on sample 05.
- [ ] A document with an error can't be approved.
- [ ] A corrected document can be approved and reopened.
- [ ] Closing the page while a document is processed leaves no file behind.

## Slice: second AI reading

### Outcome

Azure OpenAI now reads the values as well as the document type. Values that Document Intelligence missed are filled in, and the screen says so. Where the two readings differ, the reviewer gets a warning and can take the other value with one click.

### Why

- **Document Intelligence stays primary.** The second reading fills gaps, but never replaces a value.
- **One AI call, not two.** Azure OpenAI already received the whole file to detect its type, so it returns the values in the same answer. It runs first and never sees the other result, so the readings are independent.
- **Fixed code decides, not a model.** The merge is a pure function, and filled values go through the same checks as all others.
- **Missing must stay missing.** The instructions forbid guessing. An invented VAT ID could hide a real problem on an invoice.
- **Formatting is not a conflict.** Capitals, spaces, and punctuation are ignored, so `NL 1234.B01` equals `NL1234B01`.
- **A conflict warns, but doesn't block.** The second reading can be the wrong one, so a person decides.

### Important locations

- `backend/app/pipelines/document_reading.py`: the instructions and the answer's shape
- `backend/app/invoices/merge.py`: filling values and finding conflicts
- `backend/app/pipelines/steps/read.py` and `merge.py`: the two pipeline steps
- `frontend/src/components/ReviewForm.tsx`: the notes under each field

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app scripts
cd ../frontend
pnpm lint
pnpm build
```

The table doesn't change. Documents you saved earlier still open, without a second reading.

### What you should observe

- Sample 05 now has its purchase order, marked as read by the second AI. Its VAT ID is still missing, because it isn't printed.
- Sample 09 still warns about its purchase order for the same reason.
- In our run, the second reading matched 154 of the 156 values in `samples/manifest.json`. One miss was only a difference in capitals. The other was the malformed VAT ID on sample 06, which it left empty.
- None of the samples has a conflict.

### Checkpoint

- [ ] All 13 samples report exactly the issues listed in `samples/manifest.json`.
- [ ] A filled value shows where it came from.
- [ ] A value that isn't printed stays empty.

## Slice: correction email

### Outcome

When an invoice has a problem that only the supplier can fix, the reviewer can ask for an email draft. It starts in the invoice's own language and can be switched to English, Dutch, German, or French. The reviewer edits it, copies it, and sends it from their own email program. The app never sends anything.

### Why

- **Fixed code decides what to ask, the AI only writes it.** A duplicate or an unclear scan is not the supplier's problem, so it is never mentioned.
- **Only on request.** Most invoices need no email, so a draft is only paid for when someone asks for it.
- **The AI gets only what it needs.** It receives the invoice values and the problems, not the file, the ledger account, or the rejection reason. That reason is an internal note.
- **Nothing invented.** The instructions forbid deadlines, payment promises, and bank details. The reviewer still reads the draft before sending it.
- **Invoices only.** A receipt is already paid, and there is often nobody to write to.
- **The language is detected with the first reading,** so it needs no extra AI call.

### Important locations

- `backend/app/correction_email/eligibility.py`: which problems a supplier can fix
- `backend/app/correction_email/draft.py`: the instructions and the draft
- `backend/app/invoices/routes.py`: `POST /api/documents/{id}/correction-email`
- `frontend/src/components/CorrectionEmailDialog.tsx`: the dialog

### Commands

```bash
cd backend
uv run --locked --no-sync ruff check app scripts
cd ../frontend
pnpm lint
pnpm build
```

Each draft costs about 1 cent, as calculated in [pricing](pricing.md).

### What you should observe

- Samples 05 to 09 offer **Draft correction email**. The other samples don't, because the supplier has nothing to fix.
- Sample 08 starts in English and gives the subtotal, VAT, and total, without saying which one is wrong.
- Correcting the problem yourself and saving removes the button.
- The button is also there after rejecting, but not after approving.

### Checkpoint

- [ ] The draft names every problem and the right invoice number.
- [ ] Changing the language writes a new draft.
- [ ] **Copy** puts the subject and the message on the clipboard.

Continue with the [online tutorial](https://learn.datalumina.com/docs/invoice-review).
