# Pricing

Pricing checked on 2026-07-19 for the project's Document Intelligence resource and the `gpt-5.6-terra` Global Standard deployment, on 2026-12-28 for logs, and on 2026-12-29 for the free container allowance. Azure prices are estimates: the final amount can vary by agreement, purchase date, tax, and exchange rate. Microsoft publishes current service prices through the [Azure Retail Prices API](https://learn.microsoft.com/rest/api/cost-management/retail-prices/azure-retail-prices).

## Cost of this setup

| Component | Tier | Standing cost | Usage cost in this project |
| --- | --- | ---: | ---: |
| Azure resource group | Platform container | €0 | €0 |
| Azure Document Intelligence | The Foundry resource in UK South (S0) | €0 | $0.01 per analyzed page. A separate F0 resource gives 500 free pages per month; the endpoint in `backend/.env` decides which one is used |
| Foundry agents on `gpt-5.6-terra` | Global Standard in UK South | $0 | The agents themselves are free. Two token-metered calls per upload; an optional third call only when a correction email is requested |
| FastAPI, React | Developer machine | No Azure charge | Local resources only |
| Azure SQL Database | Free offer in UK South, serverless | €0 | First 100,000 vCore seconds, 32 GB of data, and 32 GB of backups per month are free. It pauses at the limit instead of charging |
| Azure Blob Storage | Pay per use | €0 | A few cents per month for the original files |
| Container Apps environment | Consumption, shared with other projects | €0 | See the hosted app |
| Azure Monitor logs | `log-core-sandbox`, kept for 30 days | €0 | The first 5 GB per month are free, then $2.88 per GB. Collection stops at 0.1 GB per day, about 3 GB per month |
| Hosted app | Container Apps, 0.5 vCPU and 1 GB, at most one copy | €0 | It sleeps when unused. About 100 hours awake per month are free for the whole subscription, then about $0.08 per hour |
| Nightly deletion | Container Apps job, 0.25 vCPU and 0.5 GB, about a minute per night | €0 | €0. It uses under 1% of the free container allowance of the subscription |
| Welcome page | GitHub Pages, public repository | €0 | €0. Visits don't reach Azure until someone chooses **Sign in** |

Each time the database wakes up, it stays on for at least an hour and uses at least 1,800 free vCore seconds. The monthly allowance covers about 55 separate sessions like that. The nightly deletion wakes it once more after each day with new documents, and not on other days. With one session per day, the allowance covers about 27 days of use per month.

The public short-context meters used here are $2.50 per million input tokens and $15.00 per million output tokens. The recognition/review call sends the source PDF, PNG, or JPEG to the `document-reader` agent. It classifies the document and can supplement fields left empty by Document Intelligence. The GL suggestion sends only normalized fields and the fixed account catalog. A correction-email request sends normalized fields plus supplier-fixable issues, not the source file.

F0 processes up to 500 pages per month. Each request is limited to the first two pages, 4 MB, and one analyze transaction per second. Azure bills Document Intelligence by pages analyzed, not by files or requests. See Microsoft's [billing and service-limit documentation](https://learn.microsoft.com/azure/ai-services/document-intelligence/service-limits?view=doc-intel-4.0.0#billing).

## Cost of processing all 13 samples

### Document Intelligence

Twelve invoices go to `prebuilt-invoice` and one fuel receipt to `prebuilt-receipt`: 13 requests and 14 pages.

| Scenario | Price | Calculation | All samples |
| --- | ---: | ---: | ---: |
| F0 resource | 500 pages/month free | 14 pages within allowance | **€0.00** |
| S0, USD retail | $10.00 / 1,000 prebuilt pages | 14 × $10 / 1,000 | **$0.14** |
| S0, EUR reference | €8.7758 / 1,000 prebuilt pages | 14 × €8.7758 / 1,000 | **€0.1229**, about **€0.12** |

One run uses 2.8% of the F0 allowance. In an otherwise unused month it fits 35 complete runs (490 pages), with ten pages left. Single-document checks and UI uploads consume the same allowance. F0 has no paid overage: after its quota is exhausted, use S0 or wait for the monthly reset.

### Foundry agents

Each document also makes two model calls:

1. Recognition and independent extraction: at most 8,000 input and 500 output tokens per document.
2. GL suggestion: at most 2,000 input and 100 output tokens per document.

For PDFs, the Responses API includes extracted text and page images in model context, so exact token usage varies with the document. Microsoft describes this in [PDF input for the Responses API](https://learn.microsoft.com/en-gb/azure/foundry/openai/how-to/responses?tabs=python-key#pdf-files). These are transparent planning envelopes, not fixed transaction prices.

```text
recognition/review input:  13 × 8,000 = 104,000 × $2.50 / 1M = $0.2600
recognition/review output: 13 ×   500 =   6,500 × $15.00 / 1M = $0.0975
recognition/review total                                      = $0.3575

GL input:                 13 × 2,000 = 26,000 × $2.50 / 1M = $0.0650
GL output:                13 ×   100 =  1,300 × $15.00 / 1M = $0.0195
GL total                                                       = $0.0845

complete 13-document model envelope                            = $0.4420
```

The complete set is therefore about **$0.44**, plus **$0.14** for Document Intelligence on S0, or nothing on F0 while its allowance remains. One ordinary hybrid document is about **$0.034** under the same two-call envelope. Dense or multi-page documents can cost more; short receipts can cost less. Responses are not cached, so deleting and reprocessing creates new usage.

## Optional correction-email cost

The correction-email model is not called during upload. It runs only when a reviewer clicks **Generate correction email**, and only for a deterministic issue the supplier can fix.

```text
input:  2,000 × $2.50 / 1M = $0.0050
output:   500 × $15.00 / 1M = $0.0075
one optional draft          = $0.0125, about 1.25 cents
```

The call returns copyable text only. It does not send an email or incur an email-provider charge.

## Recheck the calculation

Query the live S0 prebuilt meter for West Europe:

```bash
for currency in USD EUR; do
  curl -sG 'https://prices.azure.com/api/retail/prices' \
    --data-urlencode "currencyCode=$currency" \
    --data-urlencode "\$filter=armRegionName eq 'westeurope' and productName eq 'Azure Document Intelligence' and skuName eq 'S0' and meterName eq 'S0 Pre-built Pages'" \
    | jq '.Items[] | {currencyCode, retailPrice, unitOfMeasure, meterName}'
done
```

Query the current Global Standard short-context token meters:

```bash
curl -sG 'https://prices.azure.com/api/retail/prices' \
  --data-urlencode 'api-version=2023-01-01-preview' \
  --data-urlencode "\$filter=productName eq 'Azure OpenAI GPT5' and contains(skuName, '5.6 terra')" \
  | jq '[.Items[] | select(.armRegionName == "swedencentral") | select(.skuName == "5.6 terra ShortCo Inp Std Gl" or .skuName == "5.6 terra ShortCo Opt Std Gl") | {skuName, retailPrice, currencyCode, unitOfMeasure}] | unique_by(.skuName)'
```

Use Azure Cost Management for the subscription's actual billed amount. The Retail Prices API does not include negotiated discounts or taxes.
