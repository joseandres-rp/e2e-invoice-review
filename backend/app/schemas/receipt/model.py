from datetime import date, time
from decimal import Decimal

from app.schemas.common import Address, ExtractedField, Money, Schema, TaxDetail


class ReceiptLineItem(Schema):
    description: ExtractedField[str]
    quantity: ExtractedField[Decimal]
    quantity_unit: ExtractedField[str]
    price: ExtractedField[Money]
    total_price: ExtractedField[Money]
    product_code: ExtractedField[str]


class Receipt(Schema):
    receipt_type: ExtractedField[str]

    merchant_name: ExtractedField[str]
    merchant_address: ExtractedField[Address]
    merchant_phone_number: ExtractedField[str]
    country_region: ExtractedField[str]

    transaction_date: ExtractedField[date]
    transaction_time: ExtractedField[time]

    subtotal: ExtractedField[Money]
    total_tax: ExtractedField[Money]
    tip: ExtractedField[Money]
    total: ExtractedField[Money]

    tax_details: list[TaxDetail]
    items: list[ReceiptLineItem]

    currency: str | None
    document_confidence: float | None
