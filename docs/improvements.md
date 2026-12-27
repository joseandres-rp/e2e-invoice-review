# Possible improvements

Ideas worth revisiting that are not part of the current build. Each entry records what we do now, what could be better, why it matters as good practice and in a portfolio, and when it would be worth the work.

## Train a custom document classifier

- **Now:** the `document_classification` pipeline asks Azure OpenAI whether a file is an invoice, a receipt, or something else. This needs no training data.
- **Improvement:** train a Document Intelligence custom classifier on our own documents and use it for this step.
- **Why it could be better:** it learns from the documents we really receive, returns a confidence score we can set a threshold on, can split one file that holds several documents, and removes the language model from this step.
- **Best practice:** choose between a trained model and a language model by measuring accuracy, cost, and speed on the same documents.
- **Portfolio value:** a side-by-side comparison shows model evaluation and trade-off decisions, not only API calls.
- **What it needs:** at least 5 samples per class and at least 2 classes, plus an `other` class or a confidence threshold for unknown documents. The corpus has 12 invoices but only 1 receipt.
- **Worth doing when:** we have a varied set of real, approved-for-use documents of each type, or classification mistakes, cost, or speed become a problem. Compare both options on the same documents and check current pricing first.
- **Reference:** [Custom classification model](https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/train/custom-classifier?view=doc-intel-4.0.0)

## Let a reviewer correct the document type

- **Now:** `process_document()` trusts the classification, so a misclassified file goes through the wrong extraction model.
- **Improvement:** show the type and its reason in the review screen, and let the reviewer change the type and run extraction again.
- **Best practice:** a person should be able to override a model decision that controls everything after it.
- **Portfolio value:** demonstrates a real human-in-the-loop workflow that a visitor can try.
- **Worth doing when:** the review screen exists.

## Publish the evaluation scripts

- **Now:** the scripts that check classification and extraction against the sample manifest are in `playground/`, which Git ignores for new files. The build-along guide mentions scripts that a fresh clone does not contain.
- **Improvement:** move the useful ones to `backend/scripts/`, the place `backend/AGENTS.md` sets aside for corpus evaluations, and keep `playground/` for private experiments.
- **Best practice:** results quoted in the docs should be reproducible by anyone who clones the repository.
- **Portfolio value:** recruiters can see how accuracy was measured, which is stronger evidence than a claim in the README.
- **Worth doing when:** the repository is shared or made public.

## Add the remaining Northstar policy rules

- **Now:** the `validate` step checks VAT ID format and totals only. Samples 05, 07, 09, and 10 have a missing VAT ID, the wrong customer, a missing purchase order, and a duplicate, and none of these is reported as a problem yet.
- **Improvement:** add the other rules from the client brief to `backend/app/invoices/validation.py`. Ignore spaces when comparing VAT IDs: sample 09 is extracted as `NL 123456782B90`.
- **Best practice:** business policy stays in plain, deterministic code that is separate from what the models extract.
- **Portfolio value:** every issue code in the sample manifest would be covered, which shows a complete business requirement.
- **Worth doing when:** documents can be approved or rejected. Duplicate detection also needs the database.

## Fill missing fields with a second extraction

- **Now:** a value that Document Intelligence misses stays empty. It did not return the purchase order printed on sample 05 or any line items from the scanned sample 11, and `prebuilt-receipt` has no field for a merchant VAT ID.
- **Improvement:** add a pipeline step where Azure OpenAI reads the same file and fills only the missing fields, marking where each value came from.
- **Best practice:** keep one primary source, never overwrite its values silently, and show provenance.
- **Portfolio value:** shows how to combine two AI services with measurable gains on known gaps.
- **Worth doing when:** the review screen can show the source of each value. The client brief already asks for this.

## Measure and override ledger suggestions

- **Now:** the pipeline suggests one general ledger account per document. The sample manifest has no expected accounts, so results were only judged by hand, and most sample line items are generic ("Facility service item 1"), which leaves the supplier name as the main clue.
- **Improvement:** add an expected account and realistic line items to the samples, report accuracy, and let the reviewer change the suggestion. Later, suggest an account per line item for mixed purchases.
- **Best practice:** measure model quality against labelled data, and keep a person responsible for accounting decisions.
- **Portfolio value:** an accuracy figure with a reproducible evaluation is far more convincing than a demo, and corrections show a complete human-in-the-loop design.
- **Worth doing when:** the review screen exists, or before publishing any claim about ledger accuracy.

## Give saved results a version

- **Now:** each result is saved as the complete API response and checked against the Pydantic model when it is opened. If that model changes in an incompatible way, older documents can no longer be opened.
- **Improvement:** store a version number with each result, and convert older versions when they are read.
- **Best practice:** old records should stay readable after the code changes.
- **Portfolio value:** shows that stored data was designed to outlive the first version of the app.
- **Worth doing when:** a field of a saved result is renamed or removed. New optional fields don't need it.

## Report progress while a document is processed

- **Now:** one request waits for up to three Azure calls. In our tests that took 7 to 10 seconds, with no sign of which step is running.
- **Improvement:** stream an event after each pipeline step, so the page can show classification, extraction, and checks as they finish.
- **Best practice:** long operations should show progress, and results that are ready should not wait for the slowest step.
- **Portfolio value:** makes the pipeline visible in a demo instead of hiding it behind a spinner.
- **Worth doing when:** the frontend has a working upload screen and the wait feels too long.

## Generate the frontend types from the API

- **Now:** `frontend/src/lib/types.ts` repeats the parts of the API response by hand. If a backend field is renamed, TypeScript does not notice and the screen shows "Not found".
- **Improvement:** generate the types from the OpenAPI schema that FastAPI already publishes at `/openapi.json`.
- **Best practice:** a contract between two systems should have one source, so a breaking change fails the build instead of the demo.
- **Portfolio value:** shows end-to-end type safety from Pydantic to React.
- **Worth doing when:** the full review screen uses most of the response. It needs one more development dependency.

## Offer a sample document to try

- **Now:** a visitor needs an invoice or receipt of their own to see what the app does. The fictional samples are only in the repository.
- **Improvement:** add a "Try a sample" button on the welcome screen that loads one of the fictional documents.
- **Best practice:** let people reach a first result without preparation, and without uploading a private document.
- **Portfolio value:** a recruiter can see a complete result, including a failed check, with two clicks.
- **Worth doing when:** the app is shown to people who don't have the repository open.

## Preview infrastructure changes in pull requests

- **Now:** a pull request only lints and builds the Bicep files. The preview of real changes runs on `main`, before a person approves the deployment. It signs in with the same identity that deploys.
- **Improvement:** add a second Azure identity that can only read, use it for every preview, and show the `what-if` result in the pull request.
- **Best practice:** a reviewer should see what will change before approving it, without giving pull requests the right to change anything.
- **Portfolio value:** shows a complete review process for infrastructure with separate read and deploy identities.
- **Worth doing when:** more than one person changes the infrastructure, or it grows beyond the database.

## Warn before the free database allowance runs out

- **Now:** when the monthly allowance is used up, the database pauses until the next month without a warning.
- **Improvement:** add an Azure Monitor alert in Bicep that sends an email when the free amount remaining is low.
- **Best practice:** a known limit should raise a warning before it causes an outage.
- **Portfolio value:** shows cost and availability were considered, not only deployment.
- **Worth doing when:** the app is used often enough to come near the limit. Check what the alert costs first.

## Keep original files in Azure Blob Storage

- **Now:** the originals are in a folder on one computer. Another computer shows the same history, but can't open the files.
- **Improvement:** store them in a private Blob Storage container defined in Bicep, with Microsoft Entra sign-in.
- **Best practice:** the record and its evidence should have the same lifetime, access rules, and backups.
- **Portfolio value:** completes the cloud storage design next to the database, without passwords or public links.
- **Worth doing when:** the app is used from more than one computer, or is hosted.

## Search and page through the history

- **Now:** the history shows the 100 newest documents. Older ones are saved but can't be reached from the screen.
- **Improvement:** add search by supplier or number, a filter for failed checks, and pages.
- **Best practice:** a list that grows should be filtered by the database, not by the browser.
- **Portfolio value:** shows query design with an index chosen for a real screen.
- **Worth doing when:** there are more documents than fit comfortably in one list.
