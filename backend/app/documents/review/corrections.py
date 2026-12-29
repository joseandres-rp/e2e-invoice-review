"""How corrections change a document. Pure functions."""

from app.documents.review.fields import ReviewFields
from app.schemas.common import DocumentType
from app.schemas.financial_document.model import FinancialDocument, Party


def read_fields(document: FinancialDocument) -> ReviewFields:
    customer = document.customer or Party()
    return ReviewFields(
        supplier_name=document.supplier.name,
        supplier_vat_id=document.supplier.vat_id,
        customer_name=customer.name,
        customer_vat_id=customer.vat_id,
        document_number=document.document_number,
        issue_date=document.issue_date,
        due_date=document.due_date,
        purchase_order=document.purchase_order,
        currency=document.currency,
        subtotal=document.subtotal,
        total_tax=document.total_tax,
        total=document.total,
    )


def apply_fields(document: FinancialDocument, fields: ReviewFields) -> FinancialDocument:
    changes = {
        "supplier": document.supplier.model_copy(update={"name": fields.supplier_name}),
        "issue_date": fields.issue_date,
        "currency": fields.currency,
        "subtotal": fields.subtotal,
        "total_tax": fields.total_tax,
        "total": fields.total,
    }
    # A receipt has none of the other values, so they are ignored.
    if document.document_type == DocumentType.INVOICE:
        changes |= {
            "supplier": document.supplier.model_copy(
                update={"name": fields.supplier_name, "vat_id": fields.supplier_vat_id}
            ),
            "customer": (document.customer or Party()).model_copy(
                update={"name": fields.customer_name, "vat_id": fields.customer_vat_id}
            ),
            "document_number": fields.document_number,
            "due_date": fields.due_date,
            "purchase_order": fields.purchase_order,
        }
    return document.model_copy(update=changes)


def changed_fields(original: ReviewFields, current: ReviewFields) -> list[str]:
    return [
        name
        for name in ReviewFields.model_fields
        if getattr(original, name) != getattr(current, name)
    ]
