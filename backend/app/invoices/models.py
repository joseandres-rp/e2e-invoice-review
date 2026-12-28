"""What is stored and returned for processed documents."""

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, StringConstraints

from app.accounting.catalog import LedgerAccount
from app.invoices.review import ReviewFields, ReviewInput
from app.invoices.validation import ValidationCheck
from app.pipelines.document_reading import DocumentClassification
from app.pipelines.ledger_classification import LedgerClassification
from app.schemas.common import DocumentType, Language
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


class DocumentResponse(ProcessedDocument):
    """The contract with the frontend. `document` and `checks` include the corrections."""

    status: ReviewStatus
    decided_at: datetime | None
    rejection_reason: str | None
    fields: ReviewFields | None
    original_fields: ReviewFields | None
    corrected_fields: list[str]
    conflicts: list[str]
    ledger_account: LedgerAccount | None
    can_approve: bool
    can_request_correction: bool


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


class ReviewRequest(BaseModel):
    fields: ReviewInput
    ledger_account: LedgerAccount


class RejectRequest(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class CorrectionEmailRequest(BaseModel):
    language: Language


class StepInfo(BaseModel):
    name: str
    label: str


class StepsEvent(BaseModel):
    """Sent first: every step that may run, in order."""

    event: Literal["steps"] = "steps"
    steps: list[StepInfo]


class StepEvent(BaseModel):
    """Sent when a step starts."""

    event: Literal["step"] = "step"
    name: str


class DoneEvent(BaseModel):
    event: Literal["done"] = "done"
    document: DocumentResponse


class ErrorEvent(BaseModel):
    event: Literal["error"] = "error"
    code: str
    message: str


type ProcessingEvent = StepsEvent | StepEvent | DoneEvent | ErrorEvent
