"""Classify a document, then extract it with the matching Document Intelligence model."""

import asyncio
from pathlib import Path

from pydantic import BaseModel

from app.pipelines.document_classification import (
    DocumentClassification,
    DocumentType,
    classify_document,
)
from app.schemas.invoice.model import Invoice
from app.schemas.receipt.model import Receipt
from app.services.azure_document_intelligence import DocumentIntelligenceService
from app.services.azure_openai import OpenAIService


class ProcessedDocument(BaseModel):
    classification: DocumentClassification
    # None when the document is neither an invoice nor a receipt.
    document: Invoice | Receipt | None


async def process_document(
    document_path: Path,
    openai: OpenAIService,
    document_intelligence: DocumentIntelligenceService,
) -> ProcessedDocument:
    classification = await classify_document(document_path, openai)

    # Document Intelligence calls block, so they run in a thread.
    match classification.document_type:
        case DocumentType.INVOICE:
            document = await asyncio.to_thread(document_intelligence.analyze_invoice, document_path)
        case DocumentType.RECEIPT:
            document = await asyncio.to_thread(document_intelligence.analyze_receipt, document_path)
        case DocumentType.OTHER:
            document = None

    return ProcessedDocument(classification=classification, document=document)
