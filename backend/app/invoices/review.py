"""The values a reviewer can correct, and how corrections change a document. Pure functions."""

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field

from app.schemas.common import DocumentType
from app.schemas.financial_document.model import FinancialDocument, Party


class ReviewFields(BaseModel):
    supplier_name: str | None = None
    supplier_vat_id: str | None = None
    customer_name: str | None = None
    customer_vat_id: str | None = None
    document_number: str | None = None
    issue_date: date | None = None
    due_date: date | None = None
    purchase_order: str | None = None
    currency: str | None = None
    subtotal: Decimal | None = None
    total_tax: Decimal | None = None
    total: Decimal | None = None


def _blank_to_none(value: object) -> object:
    return (value.strip() or None) if isinstance(value, str) else value


BlankAsNone = BeforeValidator(_blank_to_none)
Name = Annotated[Annotated[str, Field(max_length=400)] | None, BlankAsNone]
ShortText = Annotated[Annotated[str, Field(max_length=100)] | None, BlankAsNone]
Day = Annotated[date | None, BlankAsNone]
Currency = Annotated[Annotated[str, Field(pattern="^[A-Z]{3}$")] | None, BlankAsNone]
Amount = Annotated[Annotated[Decimal, Field(max_digits=18, decimal_places=2)] | None, BlankAsNone]


class ReviewInput(ReviewFields):
    """The same values as typed by a person, so they are checked strictly."""

    supplier_name: Name = None
    supplier_vat_id: ShortText = None
    customer_name: Name = None
    customer_vat_id: ShortText = None
    document_number: ShortText = None
    issue_date: Day = None
    due_date: Day = None
    purchase_order: ShortText = None
    currency: Currency = None
    subtotal: Amount = None
    total_tax: Amount = None
    total: Amount = None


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
