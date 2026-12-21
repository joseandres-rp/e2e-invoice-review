from datetime import date
from decimal import Decimal

from app.schemas.common import Address, ExtractedField, Money, Schema, TaxDetail


class InvoiceLineItem(Schema):
    description: ExtractedField[str]
    quantity: ExtractedField[Decimal]
    unit: ExtractedField[str]
    unit_price: ExtractedField[Money]
    amount: ExtractedField[Money]
    tax: ExtractedField[Money]
    tax_rate: ExtractedField[str]
    product_code: ExtractedField[str]
    item_date: ExtractedField[date]


class Invoice(Schema):
    invoice_number: ExtractedField[str]
    invoice_date: ExtractedField[date]
    due_date: ExtractedField[date]
    purchase_order: ExtractedField[str]

    vendor_name: ExtractedField[str]
    vendor_address: ExtractedField[Address]
    vendor_tax_id: ExtractedField[str]

    customer_name: ExtractedField[str]
    customer_address: ExtractedField[Address]
    customer_tax_id: ExtractedField[str]

    subtotal: ExtractedField[Money]
    total_discount: ExtractedField[Money]
    total_tax: ExtractedField[Money]
    invoice_total: ExtractedField[Money]
    amount_due: ExtractedField[Money]
    payment_term: ExtractedField[str]

    tax_details: list[TaxDetail]
    items: list[InvoiceLineItem]

    currency: str | None
    document_confidence: float | None
