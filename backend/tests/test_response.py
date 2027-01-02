import pytest

from app.accounting.catalog import LedgerAccount
from app.documents.database.records import ReviewStatus
from app.documents.response import build_response
from app.documents.review.corrections import read_fields
from app.documents.review.fields import ReviewFields
from app.schemas.financial_document.model import Party
from tests.examples import SUPPLIER_VAT_ID, failed_codes, make_invoice, make_receipt, make_record

WRONG_VAT_ID = Party(name="Supplier", vat_id="DE-NOT-A-VAT")


def test_correct_invoice_can_be_approved():
    response = build_response(make_record(make_invoice()))

    assert response.can_approve
    assert not response.can_request_correction
    assert response.ledger_account == LedgerAccount.MAINTENANCE


def test_error_blocks_approval_and_allows_a_correction_email():
    response = build_response(make_record(make_invoice(supplier=WRONG_VAT_ID)))

    assert not response.can_approve
    assert response.can_request_correction


def test_warning_allows_both():
    response = build_response(make_record(make_invoice(purchase_order=None)))

    assert response.can_approve
    assert response.can_request_correction


@pytest.mark.parametrize("status", [ReviewStatus.APPROVED, ReviewStatus.REJECTED])
def test_decided_document_cannot_be_approved_again(status):
    response = build_response(make_record(make_invoice(), status=status))

    assert not response.can_approve


def test_rejected_invoice_can_still_get_an_email_but_an_approved_one_cannot():
    invoice = make_invoice(purchase_order=None)

    rejected = build_response(make_record(invoice, status=ReviewStatus.REJECTED))
    approved = build_response(make_record(invoice, status=ReviewStatus.APPROVED))

    assert rejected.can_request_correction
    assert not approved.can_request_correction


def test_correction_is_checked_again_and_keeps_the_original():
    invoice = make_invoice(supplier=WRONG_VAT_ID)
    corrections = read_fields(invoice).model_copy(update={"supplier_vat_id": SUPPLIER_VAT_ID})

    response = build_response(make_record(invoice, corrections=corrections))

    assert response.can_approve
    assert response.corrected_fields == ["supplier_vat_id"]
    assert response.fields.supplier_vat_id == SUPPLIER_VAT_ID
    assert response.original_fields.supplier_vat_id == "DE-NOT-A-VAT"


def test_corrected_value_is_no_longer_a_conflict():
    invoice = make_invoice()
    second = ReviewFields(document_number="DE-7", purchase_order="PO-9")
    corrections = read_fields(invoice).model_copy(update={"document_number": "DE-7"})

    before = build_response(make_record(invoice, second))
    after = build_response(make_record(invoice, second, corrections=corrections))

    assert before.conflicts == ["document_number", "purchase_order"]
    assert after.conflicts == ["purchase_order"]


def test_duplicate_blocks_approval_but_is_not_for_the_supplier():
    response = build_response(make_record(make_invoice(), duplicate_of="first.pdf"))

    assert failed_codes(response.checks) == {"duplicate_invoice"}
    assert not response.can_approve
    assert not response.can_request_correction


def test_receipt_never_gets_a_correction_email():
    response = build_response(make_record(make_receipt(currency=None)))

    assert not response.can_approve
    assert not response.can_request_correction


def test_other_document_can_only_be_looked_at():
    response = build_response(make_record(None))

    assert response.fields is None
    assert response.checks == []
    assert response.ledger_account is None
    assert not response.can_approve
    assert not response.can_request_correction


def test_reviewer_choice_wins_over_the_suggestion():
    response = build_response(make_record(make_invoice(), ledger_account=LedgerAccount.FUEL))

    assert response.ledger_account == LedgerAccount.FUEL
