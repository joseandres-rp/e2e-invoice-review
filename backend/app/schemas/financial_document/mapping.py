"""Map an `Invoice` or `Receipt` into a `FinancialDocument`.

Values are copied as extracted. Missing values stay `None`; nothing is guessed.
"""

from decimal import Decimal

from app.schemas.common import DocumentType, ExtractedField, Money
from app.schemas.financial_document.model import FinancialDocument, LineItem, Party
from app.schemas.invoice.model import Invoice
from app.schemas.receipt.model import Receipt


def from_invoice(invoice: Invoice) -> FinancialDocument:
    return FinancialDocument(
        document_type=DocumentType.INVOICE,
        supplier=Party(
            name=invoice.vendor_name.value,
            address=invoice.vendor_address.value,
            vat_id=invoice.vendor_tax_id.value,
        ),
        customer=Party(
            name=invoice.customer_name.value,
            address=invoice.customer_address.value,
            vat_id=invoice.customer_tax_id.value,
        ),
        document_number=invoice.invoice_number.value,
        issue_date=invoice.invoice_date.value,
        due_date=invoice.due_date.value,
        purchase_order=invoice.purchase_order.value,
        currency=invoice.currency,
        subtotal=_amount(invoice.subtotal),
        total_tax=_amount(invoice.total_tax),
        total=_amount(invoice.invoice_total),
        line_items=[
            LineItem(
                description=item.description.value,
                quantity=item.quantity.value,
                unit_price=_amount(item.unit_price),
                amount=_amount(item.amount),
                tax_rate=item.tax_rate.value,
            )
            for item in invoice.items
        ],
    )


def from_receipt(receipt: Receipt) -> FinancialDocument:
    # `prebuilt-receipt` has no merchant VAT ID, customer, number, due date, or PO.
    return FinancialDocument(
        document_type=DocumentType.RECEIPT,
        supplier=Party(
            name=receipt.merchant_name.value,
            address=receipt.merchant_address.value,
        ),
        issue_date=receipt.transaction_date.value,
        expense_category=receipt.receipt_type.value,
        currency=receipt.currency,
        subtotal=_amount(receipt.subtotal),
        total_tax=_amount(receipt.total_tax),
        total=_amount(receipt.total),
        line_items=[
            LineItem(
                description=item.description.value,
                quantity=item.quantity.value,
                unit_price=_amount(item.price),
                amount=_amount(item.total_price),
            )
            for item in receipt.items
        ],
    )


def _amount(field: ExtractedField[Money]) -> Decimal | None:
    return None if field.value is None else field.value.amount
