"""Northstar's rules for invoices and receipts. Pure functions: no network, no database."""

from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from enum import StrEnum

from stdnum.eu import vat
from stdnum.exceptions import ValidationError

from app.config import MIN_CONFIDENCE, NORTHSTAR_VAT_ID
from app.schemas.common import DocumentType, Schema
from app.schemas.financial_document.model import FinancialDocument

TOTAL_TOLERANCE = Decimal("0.01")


class CheckStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    NOT_CHECKED = "not_checked"


class Severity(StrEnum):
    ERROR = "error"  # Blocks approval.
    WARNING = "warning"


class ValidationCheck(Schema):
    name: str
    status: CheckStatus
    message: str
    issue_code: str | None = None
    severity: Severity = Severity.ERROR

    @property
    def blocks_approval(self) -> bool:
        return self.status == CheckStatus.FAILED and self.severity == Severity.ERROR


def validate_document(
    document: FinancialDocument,
    confidence: float | None = None,
    duplicate_of: str | None = None,
    conflicts: Sequence[str] | None = None,
) -> list[ValidationCheck]:
    if document.document_type == DocumentType.RECEIPT:
        checks = _receipt_checks(document)
    else:
        checks = _invoice_checks(document, duplicate_of)
    return [*checks, check_conflicts(conflicts), check_confidence(confidence)]


def _invoice_checks(document: FinancialDocument, duplicate_of: str | None) -> list[ValidationCheck]:
    customer = document.customer
    return [
        check_required("vendor_name", document.supplier.name),
        check_vendor_vat_id(document.supplier.vat_id),
        check_required("customer_name", customer and customer.name),
        check_customer_vat_id(customer and customer.vat_id),
        check_required("invoice_number", document.document_number),
        check_required("invoice_date", document.issue_date),
        check_required("currency", document.currency),
        check_amount("total_amount", document.total),
        check_due_date(document.issue_date, document.due_date),
        check_totals(document),
        check_duplicate(duplicate_of),
        check_purchase_order(document.purchase_order),
    ]


def _receipt_checks(document: FinancialDocument) -> list[ValidationCheck]:
    return [
        check_required("merchant_name", document.supplier.name),
        check_required("transaction_date", document.issue_date),
        check_required("currency", document.currency),
        check_required("vat_amount", document.total_tax),
        check_amount("total_amount", document.total),
        check_totals(document),
    ]


def check_required(name: str, value: object) -> ValidationCheck:
    if value is None or value == "":
        return _failed(name, "This value is missing.", f"{name}_required")
    return _passed(name, "Found.")


def check_amount(name: str, amount: Decimal | None) -> ValidationCheck:
    if amount is not None and amount <= 0:
        return _failed(name, "The total must be more than zero.", f"{name}_not_positive")
    return check_required(name, amount)


def check_vendor_vat_id(vat_id: str | None) -> ValidationCheck:
    """Check the EU format and checksum. This does not prove the VAT ID is registered."""
    name = "vendor_vat_id"
    if vat_id is None:
        return check_required(name, vat_id)
    if _compact_vat_id(vat_id) is None:
        message = f"'{vat_id}' is not a valid EU VAT ID format or checksum."
        return _failed(name, message, f"{name}_invalid")
    return _passed(name, "EU VAT ID format and checksum are valid.")


def check_customer_vat_id(vat_id: str | None) -> ValidationCheck:
    name = "customer_vat_id"
    if vat_id is None:
        return check_required(name, vat_id)
    if _compact_vat_id(vat_id) != _compact_vat_id(NORTHSTAR_VAT_ID):
        message = f"'{vat_id}' is not Northstar's VAT ID, {NORTHSTAR_VAT_ID}."
        return _failed(name, message, f"{name}_mismatch")
    return _passed(name, "This is Northstar's VAT ID.")


def check_due_date(issue_date: date | None, due_date: date | None) -> ValidationCheck:
    name = "due_date"
    if issue_date is None or due_date is None:
        return _not_checked(name, "The invoice date or due date is missing.")
    if due_date < issue_date:
        return _failed(name, "The due date is before the invoice date.", f"{name}_invalid")
    return _passed(name, "The due date is not before the invoice date.")


def check_totals(document: FinancialDocument) -> ValidationCheck:
    prefix = "receipt" if document.document_type == DocumentType.RECEIPT else "invoice"
    name = f"{prefix}_total"
    if document.subtotal is None or document.total_tax is None or document.total is None:
        return _not_checked(name, "Subtotal, VAT, or total is missing.")

    expected = document.subtotal + document.total_tax
    if abs(expected - document.total) > TOTAL_TOLERANCE:
        message = f"Subtotal plus VAT is {expected:.2f}, but the total is {document.total:.2f}."
        return _failed(name, message, f"{name}_mismatch")
    return _passed(name, "Subtotal plus VAT matches the total.")


def check_duplicate(duplicate_of: str | None) -> ValidationCheck:
    name = "duplicate"
    if duplicate_of is not None:
        message = f"'{duplicate_of}' has the same supplier and invoice number."
        return _failed(name, message, "duplicate_invoice")
    return _passed(name, "No other saved invoice has this supplier and number.")


def check_purchase_order(purchase_order: str | None) -> ValidationCheck:
    name = "purchase_order"
    if purchase_order is None:
        message = "No purchase order was found."
        return _failed(name, message, f"{name}_missing", Severity.WARNING)
    return _passed(name, "Found.")


def check_conflicts(conflicts: Sequence[str] | None) -> ValidationCheck:
    """The primary value is kept, so a person should compare it with the document."""
    name = "conflict"
    if conflicts is None:
        return _not_checked(name, "This document was only read once.")
    if conflicts:
        fields = ", ".join(conflicts).replace("_", " ").replace("vat id", "VAT ID")
        message = f"The two AI readings differ for: {fields}."
        return _failed(name, message, "reading_conflict", Severity.WARNING)
    return _passed(name, "The two AI readings agree.")


def check_confidence(confidence: float | None) -> ValidationCheck:
    """Use the whole document: single values score low even on clean, correct invoices."""
    name = "confidence"
    if confidence is None:
        return _not_checked(name, "No confidence was reported.")
    if confidence < MIN_CONFIDENCE:
        message = f"Confidence is only {confidence:.0%}. Compare the values with the document."
        return _failed(name, message, "low_confidence", Severity.WARNING)
    return _passed(name, "The document was easy to read.")


def _compact_vat_id(vat_id: str) -> str | None:
    """Return the VAT ID without spaces or dots, or None if it is not valid."""
    try:
        return vat.validate(vat_id)
    except ValidationError:
        return None


def _passed(name: str, message: str) -> ValidationCheck:
    return ValidationCheck(name=name, status=CheckStatus.PASSED, message=message)


def _not_checked(name: str, message: str) -> ValidationCheck:
    return ValidationCheck(name=name, status=CheckStatus.NOT_CHECKED, message=message)


def _failed(
    name: str, message: str, issue_code: str, severity: Severity = Severity.ERROR
) -> ValidationCheck:
    return ValidationCheck(
        name=name,
        status=CheckStatus.FAILED,
        message=message,
        issue_code=issue_code,
        severity=severity,
    )
