"""A correct invoice and receipt that the tests start from, and small helpers."""

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.accounting.catalog import LedgerAccount
from app.config import NORTHSTAR_VAT_ID
from app.documents.database.records import DocumentRecord, ProcessedDocument
from app.documents.review.fields import ReviewFields
from app.documents.validation.models import CheckStatus, ValidationCheck
from app.pipelines.document_reading import DocumentClassification
from app.pipelines.ledger_classification import LedgerClassification
from app.schemas.common import DocumentType
from app.schemas.financial_document.model import FinancialDocument, Party

DOCUMENT_ID = UUID("00000000-0000-0000-0000-000000000001")
SUPPLIER_VAT_ID = "DE136695976"


def make_invoice(**changes: Any) -> FinancialDocument:
    values = {
        "document_type": DocumentType.INVOICE,
        "supplier": Party(name="Rhein Wartung GmbH", vat_id=SUPPLIER_VAT_ID),
        "customer": Party(name="Northstar Facilities B.V.", vat_id=NORTHSTAR_VAT_ID),
        "document_number": "DE-1",
        "issue_date": date(2026, 7, 1),
        "due_date": date(2026, 7, 31),
        "purchase_order": "PO-1",
        "currency": "EUR",
        "subtotal": Decimal("100.00"),
        "total_tax": Decimal("21.00"),
        "total": Decimal("121.00"),
        "line_items": [],
    }
    return FinancialDocument(**values | changes)


def make_receipt(**changes: Any) -> FinancialDocument:
    values = {
        "document_type": DocumentType.RECEIPT,
        "supplier": Party(name="North Sea Fuel B.V."),
        "issue_date": date(2026, 7, 19),
        "currency": "EUR",
        "subtotal": Decimal("50.00"),
        "total_tax": Decimal("10.50"),
        "total": Decimal("60.50"),
        "line_items": [],
    }
    return FinancialDocument(**values | changes)


def make_record(
    document: FinancialDocument | None,
    second_reading: ReviewFields | None = None,
    **changes: Any,
) -> DocumentRecord:
    document_type = document.document_type if document else DocumentType.OTHER
    processed = ProcessedDocument(
        id=DOCUMENT_ID,
        processed_at=datetime(2026, 7, 20, tzinfo=UTC),
        file_name="document.pdf",
        classification=DocumentClassification(document_type=document_type, reason="Example."),
        extracted=None,
        document=document,
        second_reading=second_reading,
        checks=[],
        ledger=document
        and LedgerClassification(account=LedgerAccount.MAINTENANCE, reason="Example."),
    )
    return DocumentRecord(processed=processed, **changes)


def failed_codes(checks: list[ValidationCheck]) -> set[str | None]:
    return {check.issue_code for check in checks if check.status == CheckStatus.FAILED}
