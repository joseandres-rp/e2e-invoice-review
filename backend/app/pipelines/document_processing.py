"""Document pipeline: classify, extract, normalize, then validate one file."""

import asyncio
from dataclasses import dataclass, replace
from pathlib import Path

from pydantic import BaseModel

from app.invoices.validation import ValidationCheck, validate_document
from app.pipelines.document_classification import DocumentClassification, classify_document
from app.pipelines.pipeline import Pipeline
from app.schemas.common import DocumentType
from app.schemas.financial_document.mapping import from_invoice, from_receipt
from app.schemas.financial_document.model import FinancialDocument
from app.schemas.invoice.model import Invoice
from app.schemas.receipt.model import Receipt
from app.services.azure_document_intelligence import DocumentIntelligenceService
from app.services.azure_openai import OpenAIService


@dataclass(frozen=True)
class DocumentState:
    document_path: Path
    openai: OpenAIService
    document_intelligence: DocumentIntelligenceService

    # Each step fills in its own result.
    classification: DocumentClassification | None = None
    extracted: Invoice | Receipt | None = None
    document: FinancialDocument | None = None
    checks: tuple[ValidationCheck, ...] = ()

    @property
    def stopped(self) -> bool:
        """Only invoices and receipts continue past classification."""
        return (
            self.classification is not None
            and self.classification.document_type == DocumentType.OTHER
        )


async def classify(state: DocumentState) -> DocumentState:
    return replace(state, classification=await classify_document(state.document_path, state.openai))


async def extract(state: DocumentState) -> DocumentState:
    if state.classification.document_type == DocumentType.INVOICE:
        analyze = state.document_intelligence.analyze_invoice
    else:
        analyze = state.document_intelligence.analyze_receipt
    # Document Intelligence calls block, so they run in a thread.
    return replace(state, extracted=await asyncio.to_thread(analyze, state.document_path))


async def normalize(state: DocumentState) -> DocumentState:
    if isinstance(state.extracted, Invoice):
        return replace(state, document=from_invoice(state.extracted))
    return replace(state, document=from_receipt(state.extracted))


async def validate(state: DocumentState) -> DocumentState:
    return replace(state, checks=tuple(validate_document(state.document)))


DOCUMENT_PIPELINE = Pipeline(classify, extract, normalize, validate)


class ProcessedDocument(BaseModel):
    """Everything after `classification` is empty when the document is `other`."""

    classification: DocumentClassification
    extracted: Invoice | Receipt | None
    document: FinancialDocument | None
    checks: list[ValidationCheck]


async def process_document(
    document_path: Path,
    openai: OpenAIService,
    document_intelligence: DocumentIntelligenceService,
) -> ProcessedDocument:
    state = await DOCUMENT_PIPELINE.run(DocumentState(document_path, openai, document_intelligence))
    return ProcessedDocument(
        classification=state.classification,
        extracted=state.extracted,
        document=state.document,
        checks=list(state.checks),
    )
