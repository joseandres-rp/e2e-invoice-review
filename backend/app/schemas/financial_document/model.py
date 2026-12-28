"""One shape for invoices and receipts, used by everything after extraction."""

from datetime import date
from decimal import Decimal

from app.schemas.common import Address, DocumentType, Schema


class Party(Schema):
    name: str | None = None
    address: Address | None = None
    vat_id: str | None = None


class LineItem(Schema):
    description: str | None = None
    quantity: Decimal | None = None
    unit_price: Decimal | None = None
    amount: Decimal | None = None
    tax_rate: str | None = None


class FinancialDocument(Schema):
    document_type: DocumentType

    supplier: Party
    customer: Party | None = None

    document_number: str | None = None
    issue_date: date | None = None
    due_date: date | None = None
    purchase_order: str | None = None
    expense_category: str | None = None

    currency: str | None = None
    subtotal: Decimal | None = None
    total_tax: Decimal | None = None
    total: Decimal | None = None

    line_items: list[LineItem]
