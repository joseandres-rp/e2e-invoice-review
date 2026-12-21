"""Map a `prebuilt-invoice` document into the `Invoice` schema."""

from azure.ai.documentintelligence.models import AnalyzedDocument

from app.schemas.common_mapping import (
    Fields,
    address_field,
    date_field,
    first_currency,
    money_field,
    number_field,
    object_list,
    string_field,
    tax_detail,
)
from app.schemas.invoice.model import Invoice, InvoiceLineItem


def to_invoice(document: AnalyzedDocument) -> Invoice:
    fields: Fields = document.fields or {}
    invoice_total = money_field(fields, "InvoiceTotal")
    subtotal = money_field(fields, "SubTotal")
    return Invoice(
        invoice_number=string_field(fields, "InvoiceId"),
        invoice_date=date_field(fields, "InvoiceDate"),
        due_date=date_field(fields, "DueDate"),
        purchase_order=string_field(fields, "PurchaseOrder"),
        vendor_name=string_field(fields, "VendorName"),
        vendor_address=address_field(fields, "VendorAddress"),
        vendor_tax_id=string_field(fields, "VendorTaxId"),
        customer_name=string_field(fields, "CustomerName"),
        customer_address=address_field(fields, "CustomerAddress"),
        customer_tax_id=string_field(fields, "CustomerTaxId"),
        subtotal=subtotal,
        total_discount=money_field(fields, "TotalDiscount"),
        total_tax=money_field(fields, "TotalTax"),
        invoice_total=invoice_total,
        amount_due=money_field(fields, "AmountDue"),
        payment_term=string_field(fields, "PaymentTerm"),
        tax_details=object_list(fields, "TaxDetails", tax_detail),
        items=object_list(fields, "Items", _line_item),
        currency=first_currency(invoice_total, subtotal),
        document_confidence=document.confidence,
    )


def _line_item(fields: Fields) -> InvoiceLineItem:
    return InvoiceLineItem(
        description=string_field(fields, "Description"),
        quantity=number_field(fields, "Quantity"),
        unit=string_field(fields, "Unit"),
        unit_price=money_field(fields, "UnitPrice"),
        amount=money_field(fields, "Amount"),
        tax=money_field(fields, "Tax"),
        tax_rate=string_field(fields, "TaxRate"),
        product_code=string_field(fields, "ProductCode"),
        item_date=date_field(fields, "Date"),
    )
