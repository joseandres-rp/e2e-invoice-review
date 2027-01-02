import asyncio
from datetime import date

import pytest

from app.documents.review.fields import ReviewFields
from app.pipelines.document_processing import process_document
from app.pipelines.document_reading import DocumentReading
from app.pipelines.ledger_classification import LedgerClassification
from app.pipelines.pipeline import Pipeline, StepResults
from app.pipelines.steps import STEPS, ExtractStep, LedgerStep, MergeStep, ReadStep, ValidateStep
from app.schemas.invoice.mapping import to_invoice
from app.schemas.receipt.mapping import to_receipt
from tests.examples import failed_codes
from tests.test_mapping import analyzed, day, money, text


class FakeAzure:
    """Plays the agents and Document Intelligence, and remembers what was called."""

    def __init__(self, document_type: str, **fields: object) -> None:
        self.reading = DocumentReading(
            document_type=document_type, reason="Example.", fields=ReviewFields(**fields)
        )
        self.calls: list[str] = []
        self.ledger_request = ""

    async def run(self, agent, content):
        self.calls.append(agent.name)
        if agent.name == "document-reader":
            return self.reading
        self.ledger_request = content
        return LedgerClassification(account="4010", reason="Example.")

    def analyze_invoice(self, content):
        self.calls.append("invoice")
        return to_invoice(
            analyzed(
                VendorName=text("Supplier"), VendorTaxId=text("DE136695976"), InvoiceTotal=money(1)
            )
        )

    def analyze_receipt(self, content):
        self.calls.append("receipt")
        return to_receipt(
            analyzed(
                MerchantName=text("Shop"),
                TransactionDate=day("2026-07-19"),
                TotalTax=money(1),
                Total=money(6),
            )
        )

    def process(self) -> StepResults:
        return asyncio.run(process_document(b"file", "application/pdf", self, self))


def test_invoice_goes_through_every_step():
    azure = FakeAzure("invoice", document_number="DE-1", supplier_name="Another supplier")

    results = azure.process()

    assert azure.calls == ["document-reader", "invoice", "ledger-classifier"]
    assert [step for step, _ in results] == STEPS
    merged = results.get(MergeStep)
    assert merged.document.document_number == "DE-1"
    assert merged.document.supplier.name == "Supplier"
    assert "reading_conflict" in failed_codes(results.get(ValidateStep))
    assert results.get(LedgerStep).account_name == "Building maintenance and repairs"


def test_receipt_uses_the_receipt_model_and_rules():
    azure = FakeAzure("receipt")

    results = azure.process()

    assert azure.calls == ["document-reader", "receipt", "ledger-classifier"]
    assert results.get(MergeStep).document.issue_date == date(2026, 7, 19)
    assert failed_codes(results.get(ValidateStep)) == set()


def test_other_document_stops_before_the_next_paid_call():
    azure = FakeAzure("other")

    results = azure.process()

    assert azure.calls == ["document-reader"]
    assert results.find(ExtractStep) is None
    with pytest.raises(LookupError):
        results.get(ExtractStep)


def test_ledger_agent_gets_no_private_values():
    azure = FakeAzure("invoice", customer_name="Northstar", customer_vat_id="NL00449544B01")

    azure.process()

    assert "Supplier" in azure.ledger_request
    for private in ("DE136695976", "NL00449544B01", "Northstar"):
        assert private not in azure.ledger_request


def test_steps_in_a_wrong_order_are_refused():
    with pytest.raises(ValueError, match="needs these steps before it"):
        Pipeline([ExtractStep, ReadStep])


def test_step_cannot_run_twice():
    with pytest.raises(ValueError, match="Two steps are named"):
        Pipeline([ReadStep, ReadStep])
