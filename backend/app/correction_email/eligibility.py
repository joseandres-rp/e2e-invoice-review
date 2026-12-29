"""Decide which problems the supplier can fix. Pure functions."""

from app.documents.validation.models import CheckStatus, ValidationCheck
from app.schemas.common import DocumentType

# Not here: duplicates, differing AI readings, and low confidence. Those are for the reviewer.
SUPPLIER_ISSUES = frozenset(
    {
        "vendor_name_required",
        "vendor_vat_id_required",
        "vendor_vat_id_invalid",
        "customer_name_required",
        "customer_vat_id_required",
        "customer_vat_id_mismatch",
        "invoice_number_required",
        "invoice_date_required",
        "currency_required",
        "total_amount_required",
        "total_amount_not_positive",
        "due_date_invalid",
        "invoice_total_mismatch",
        "purchase_order_missing",
    }
)


def find_supplier_issues(
    document_type: DocumentType, checks: list[ValidationCheck]
) -> list[ValidationCheck]:
    """Return the failed checks to ask about. A receipt is already paid, so it has none."""
    if document_type != DocumentType.INVOICE:
        return []
    return [
        check
        for check in checks
        if check.status == CheckStatus.FAILED and check.issue_code in SUPPLIER_ISSUES
    ]
