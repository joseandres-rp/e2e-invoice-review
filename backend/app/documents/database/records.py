"""What the database keeps for each processed document."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel

from app.accounting.catalog import LedgerAccount
from app.documents.review.fields import ReviewFields
from app.documents.validation.models import ValidationCheck
from app.pipelines.document_reading import DocumentClassification
from app.pipelines.ledger_classification import LedgerClassification
from app.schemas.common import DocumentType
from app.schemas.financial_document.model import FinancialDocument
from app.schemas.invoice.model import Invoice
from app.schemas.receipt.model import Receipt


class ReviewStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ProcessedDocument(BaseModel):
    """What the pipeline found. Stored once and never changed.

    For `other`, everything after `classification` is empty.
    """

    id: UUID
    processed_at: datetime
    file_name: str
    classification: DocumentClassification
    extracted: Invoice | Receipt | None
    document: FinancialDocument | None
    # Empty for documents processed before there was a second reading.
    second_reading: ReviewFields | None = None
    filled_fields: list[str] = []
    checks: list[ValidationCheck]
    ledger: LedgerClassification | None


class DocumentRecord(BaseModel):
    """One saved document: what the pipeline found, and what a person did with it."""

    processed: ProcessedDocument
    status: ReviewStatus = ReviewStatus.PENDING
    corrections: ReviewFields | None = None
    ledger_account: LedgerAccount | None = None
    rejection_reason: str | None = None
    decided_at: datetime | None = None
    duplicate_of: str | None = None


class DocumentSummary(BaseModel):
    """One line of the history."""

    id: UUID
    processed_at: datetime
    file_name: str
    document_type: DocumentType
    supplier_name: str | None
    document_number: str | None
    issue_date: date | None
    currency: str | None
    total: Decimal | None
    failed_checks: int
    status: ReviewStatus
    is_duplicate: bool
