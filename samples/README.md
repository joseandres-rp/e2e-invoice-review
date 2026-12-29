# Sample documents

Twelve fictional invoices and one fuel receipt, in English, Dutch, German, and French. Upload one in the app to see a scenario. All names and VAT IDs are made up; the VAT IDs only have a valid checksum. Never add a real document to this repository.

| File | What it shows |
| --- | --- |
| `01-en-happy-classic.pdf` | A correct invoice in English |
| `02-nl-happy-compact.pdf` | A correct invoice in Dutch |
| `03-de-happy-modern.pdf` | A correct invoice in German |
| `04-fr-happy-classic.pdf` | A correct invoice in French |
| `05-nl-missing-vendor-vat.pdf` | The supplier's VAT ID is missing |
| `06-de-invalid-vendor-vat.pdf` | The supplier's VAT ID is not valid |
| `07-fr-wrong-customer-vat.pdf` | The customer's VAT ID is not Northstar's |
| `08-en-total-mismatch.pdf` | Subtotal and VAT don't add up to the total |
| `09-nl-missing-po.pdf` | The purchase order is missing. This is a warning, so it can still be approved |
| `10-de-duplicate.pdf` | A repeated invoice. Process `03-de-happy-modern.pdf` first |
| `11-fr-scan-quality.png` | A scan of poor quality |
| `12-en-two-page.pdf` | An invoice of two pages |
| `13-nl-fuel-receipt.png` | A fuel receipt, which follows its own rules |

The upload screen offers `02`, `08`, and `13`. Their copies are in `frontend/src/assets/samples/`; update both when one changes.

[`manifest.json`](manifest.json) lists the expected type, values, and problems of each document. Compare it with what the app shows. No script in this repository reads it.

Processing a document makes paid Azure calls. See [pricing](../docs/pricing.md).

Optional external research datasets:

- [FATURA](https://zenodo.org/records/8261508): 10,000 synthetic English invoices across 50 layouts, CC BY 4.0.
- [DocILE](https://docile.rossum.ai/): annotated and synthetic business documents with research access.
- [CORD](https://github.com/clovaai/cord): Indonesian receipts, useful for expanding receipt evaluation.
- [SROIE](https://arxiv.org/abs/2103.10213): scanned receipt OCR benchmark.
