"""What the API returns for processed documents."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel

from app.invoices.validation import CheckStatus, ValidationCheck
from app.pipelines.document_classification import DocumentClassification
from app.pipelines.ledger_classification import LedgerClassification
from app.schemas.common import DocumentType
from app.schemas.financial_document.model import FinancialDocument
from app.schemas.invoice.model import Invoice
from app.schemas.receipt.model import Receipt


class DocumentResponse(BaseModel):
    """The contract with the frontend. For `other`, everything after `classification` is empty."""

    id: UUID
    processed_at: datetime
    file_name: str
    classification: DocumentClassification
    extracted: Invoice | Receipt | None
    document: FinancialDocument | None
    checks: list[ValidationCheck]
    ledger: LedgerClassification | None

    @property
    def failed_checks(self) -> int:
        return sum(check.status == CheckStatus.FAILED for check in self.checks)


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
