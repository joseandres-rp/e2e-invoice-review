"""Northstar's rules: which checks an invoice and a receipt get. Pure functions."""

from collections.abc import Sequence

from app.documents.validation.checks import (
    check_amount,
    check_confidence,
    check_conflicts,
    check_customer_vat_id,
    check_due_date,
    check_duplicate,
    check_purchase_order,
    check_required,
    check_totals,
    check_vendor_vat_id,
)
from app.documents.validation.models import ValidationCheck
from app.schemas.common import DocumentType
from app.schemas.financial_document.model import FinancialDocument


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
