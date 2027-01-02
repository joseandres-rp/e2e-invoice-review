"""Document Intelligence answers, in the format of its API, mapped to the app's own shapes."""

from datetime import date, time
from decimal import Decimal

from azure.ai.documentintelligence.models import AnalyzedDocument

from app.schemas.financial_document.mapping import from_invoice, from_receipt
from app.schemas.financial_document.model import LineItem, Party
from app.schemas.invoice.mapping import to_invoice
from app.schemas.receipt.mapping import to_receipt


def text(value: str) -> dict:
    return {"type": "string", "valueString": value, "content": value, "confidence": 0.9}


def day(value: str) -> dict:
    return {"type": "date", "valueDate": value, "confidence": 0.9}


def number(value: float) -> dict:
    return {"type": "number", "valueNumber": value}


def money(amount: float, currency: str | None = "EUR") -> dict:
    return {"type": "currency", "valueCurrency": {"amount": amount, "currencyCode": currency}}


def items(*rows: dict) -> dict:
    return {"type": "array", "valueArray": [{"type": "object", "valueObject": r} for r in rows]}


def analyzed(**fields: dict) -> AnalyzedDocument:
    return AnalyzedDocument({"docType": "example", "confidence": 0.95, "fields": fields})


def test_invoice():
    invoice = to_invoice(
        analyzed(
            InvoiceId=text("DE-1"),
            InvoiceDate=day("2026-07-01"),
            DueDate=day("2026-07-31"),
            PurchaseOrder=text("PO-1"),
            VendorName=text("Rhein Wartung GmbH"),
            VendorTaxId=text("DE136695976"),
            CustomerName=text("Northstar"),
            CustomerTaxId=text("NL00449544B01"),
            SubTotal=money(100.1),
            TotalTax=money(21.02),
            InvoiceTotal=money(121.12),
            Items=items(
                {
                    "Description": text("Repair"),
                    "Quantity": number(2),
                    "UnitPrice": money(50.05),
                    "Amount": money(100.1),
                    "TaxRate": text("21 %"),
                }
            ),
        )
    )
    document = from_invoice(invoice)

    assert invoice.invoice_number.confidence == 0.9
    assert invoice.invoice_number.content == "DE-1"
    assert invoice.document_confidence == 0.95
    assert document.supplier == Party(name="Rhein Wartung GmbH", vat_id="DE136695976")
    assert document.customer == Party(name="Northstar", vat_id="NL00449544B01")
    assert document.document_number == "DE-1"
    assert document.issue_date == date(2026, 7, 1)
    assert document.due_date == date(2026, 7, 31)
    assert document.purchase_order == "PO-1"
    assert document.currency == "EUR"
    # Exact amounts: a float would make 100.1 + 21.02 differ from 121.12.
    assert document.subtotal + document.total_tax == document.total == Decimal("121.12")
    assert document.line_items == [
        LineItem(
            description="Repair",
            quantity=Decimal("2"),
            unit_price=Decimal("50.05"),
            amount=Decimal("100.1"),
            tax_rate="21 %",
        )
    ]


def test_receipt():
    receipt = to_receipt(
        analyzed(
            MerchantName=text("North Sea Fuel B.V."),
            TransactionDate=day("2026-07-19"),
            TransactionTime={"type": "time", "valueTime": "14:32:00"},
            Subtotal=money(50),
            TotalTax=money(10.5),
            Total=money(60.5),
            TaxDetails=items({"Amount": money(10.5), "Rate": number(0.21)}),
            Items=items({"Description": text("Euro 95"), "TotalPrice": money(60.5)}),
        )
    )
    document = from_receipt(receipt)

    assert receipt.transaction_time.value == time(14, 32)
    assert receipt.tax_details[0].rate.value == "0.21"
    assert document.supplier == Party(name="North Sea Fuel B.V.")
    assert document.customer is None
    assert document.issue_date == date(2026, 7, 19)
    assert document.total == Decimal("60.5")
    assert document.line_items[0].amount == Decimal("60.5")


def test_missing_values_stay_empty():
    for document in (from_invoice(to_invoice(analyzed())), from_receipt(to_receipt(analyzed()))):
        assert document.supplier == Party()
        assert document.issue_date is None
        assert document.currency is None
        assert document.total is None
        assert document.line_items == []


def test_document_without_fields():
    assert to_invoice(AnalyzedDocument({"docType": "invoice"})).invoice_number.value is None


def test_text_that_was_not_understood_is_kept_without_a_value():
    invoice = to_invoice(analyzed(InvoiceDate={"type": "date", "content": "soon"}))

    assert invoice.invoice_date.value is None
    assert invoice.invoice_date.content == "soon"


def test_currency_comes_from_the_subtotal_when_the_total_has_none():
    invoice = to_invoice(analyzed(InvoiceTotal=money(121, None), SubTotal=money(100, "EUR")))

    assert invoice.currency == "EUR"
