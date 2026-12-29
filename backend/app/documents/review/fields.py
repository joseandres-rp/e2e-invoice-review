"""The values a reviewer can correct."""

from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, Field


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
