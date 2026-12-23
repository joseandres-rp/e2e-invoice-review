"""Pure validation rules for normalized documents. No network calls."""

from decimal import Decimal
from enum import StrEnum

from stdnum.eu import vat
from stdnum.exceptions import ValidationError

from app.schemas.common import DocumentType, Schema
from app.schemas.financial_document.model import FinancialDocument

TOTAL_TOLERANCE = Decimal("0.01")


class CheckStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    NOT_CHECKED = "not_checked"


class ValidationCheck(Schema):
    name: str
    status: CheckStatus
    message: str
    issue_code: str | None = None


def validate_document(document: FinancialDocument) -> list[ValidationCheck]:
    checks = [check_vat_id("vendor", document.supplier.vat_id)]
    if document.customer is not None:
        checks.append(check_vat_id("customer", document.customer.vat_id))
    checks.append(check_totals(document))
    return checks


def check_vat_id(party: str, vat_id: str | None) -> ValidationCheck:
    """Check the EU format and checksum. This does not prove the VAT ID is registered."""
    name = f"{party}_vat_id"
    if vat_id is None:
        return ValidationCheck(
            name=name, status=CheckStatus.NOT_CHECKED, message=f"No {party} VAT ID was extracted."
        )
    try:
        vat.validate(vat_id)
    except ValidationError:
        return ValidationCheck(
            name=name,
            status=CheckStatus.FAILED,
            message=f"'{vat_id}' is not a valid EU VAT ID format or checksum.",
            issue_code=f"{name}_invalid",
        )
    return ValidationCheck(
        name=name, status=CheckStatus.PASSED, message="EU VAT ID format and checksum are valid."
    )


def check_totals(document: FinancialDocument) -> ValidationCheck:
    prefix = "receipt" if document.document_type == DocumentType.RECEIPT else "invoice"
    name = f"{prefix}_total"
    if document.subtotal is None or document.total_tax is None or document.total is None:
        return ValidationCheck(
            name=name,
            status=CheckStatus.NOT_CHECKED,
            message="Subtotal, VAT, or total was not extracted.",
        )

    expected = document.subtotal + document.total_tax
    if abs(expected - document.total) > TOTAL_TOLERANCE:
        return ValidationCheck(
            name=name,
            status=CheckStatus.FAILED,
            message=f"Subtotal plus VAT is {expected:.2f}, but the total is {document.total:.2f}.",
            issue_code=f"{name}_mismatch",
        )
    return ValidationCheck(
        name=name, status=CheckStatus.PASSED, message="Subtotal plus VAT matches the total."
    )
