"""Map a `prebuilt-receipt` document into the `Receipt` schema."""

from azure.ai.documentintelligence.models import AnalyzedDocument

from app.schemas.common_mapping import (
    Fields,
    address_field,
    country_field,
    date_field,
    first_currency,
    money_field,
    number_field,
    object_list,
    phone_field,
    string_field,
    tax_detail,
    time_field,
)
from app.schemas.receipt.model import Receipt, ReceiptLineItem


def to_receipt(document: AnalyzedDocument) -> Receipt:
    fields: Fields = document.fields or {}
    total = money_field(fields, "Total")
    subtotal = money_field(fields, "Subtotal")
    return Receipt(
        receipt_type=string_field(fields, "ReceiptType"),
        merchant_name=string_field(fields, "MerchantName"),
        merchant_address=address_field(fields, "MerchantAddress"),
        merchant_phone_number=phone_field(fields, "MerchantPhoneNumber"),
        country_region=country_field(fields, "CountryRegion"),
        transaction_date=date_field(fields, "TransactionDate"),
        transaction_time=time_field(fields, "TransactionTime"),
        subtotal=subtotal,
        total_tax=money_field(fields, "TotalTax"),
        tip=money_field(fields, "Tip"),
        total=total,
        tax_details=object_list(fields, "TaxDetails", tax_detail),
        items=object_list(fields, "Items", _line_item),
        currency=first_currency(total, subtotal),
        document_confidence=document.confidence,
    )


def _line_item(fields: Fields) -> ReceiptLineItem:
    return ReceiptLineItem(
        description=string_field(fields, "Description"),
        quantity=number_field(fields, "Quantity"),
        quantity_unit=string_field(fields, "QuantityUnit"),
        price=money_field(fields, "Price"),
        total_price=money_field(fields, "TotalPrice"),
        product_code=string_field(fields, "ProductCode"),
    )
