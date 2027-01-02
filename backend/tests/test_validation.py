from datetime import date
from decimal import Decimal

import pytest

from app.config import NORTHSTAR_VAT_ID
from app.documents.validation.checks import (
    check_amount,
    check_confidence,
    check_conflicts,
    check_customer_vat_id,
    check_due_date,
    check_totals,
    check_vendor_vat_id,
)
from app.documents.validation.models import CheckStatus
from app.documents.validation.policy import validate_document
from app.schemas.financial_document.model import Party
from tests.examples import failed_codes, make_invoice, make_receipt


def test_correct_documents_have_no_problems():
    assert failed_codes(validate_document(make_invoice(), 0.95, None, [])) == set()
    assert failed_codes(validate_document(make_receipt(), 0.95, None, [])) == set()


@pytest.mark.parametrize(
    ("changes", "issue_code"),
    [
        ({"supplier": Party(vat_id="DE136695976")}, "vendor_name_required"),
        ({"supplier": Party(name="Supplier")}, "vendor_vat_id_required"),
        ({"supplier": Party(name="Supplier", vat_id="DE-NOT-A-VAT")}, "vendor_vat_id_invalid"),
        ({"customer": Party(vat_id=NORTHSTAR_VAT_ID)}, "customer_name_required"),
        ({"customer": Party(name="Northstar")}, "customer_vat_id_required"),
        (
            {"customer": Party(name="Northstar", vat_id="FR40303265045")},
            "customer_vat_id_mismatch",
        ),
        ({"document_number": None}, "invoice_number_required"),
        ({"issue_date": None}, "invoice_date_required"),
        ({"currency": None}, "currency_required"),
        ({"total": None}, "total_amount_required"),
        ({"due_date": date(2026, 6, 30)}, "due_date_invalid"),
        ({"total": Decimal("125.00")}, "invoice_total_mismatch"),
    ],
)
def test_invoice_errors_block_approval(changes, issue_code):
    checks = validate_document(make_invoice(**changes))

    assert failed_codes(checks) == {issue_code}
    assert any(check.blocks_approval for check in checks)


def test_invoice_without_a_customer_reports_both_values():
    checks = validate_document(make_invoice(customer=None))

    assert failed_codes(checks) == {"customer_name_required", "customer_vat_id_required"}


def test_duplicate_blocks_approval():
    checks = validate_document(make_invoice(), duplicate_of="first.pdf")

    assert failed_codes(checks) == {"duplicate_invoice"}
    assert any(check.blocks_approval for check in checks)


@pytest.mark.parametrize(
    ("changes", "options", "issue_code"),
    [
        ({"purchase_order": None}, {}, "purchase_order_missing"),
        ({}, {"confidence": 0.79}, "low_confidence"),
        ({}, {"conflicts": ["supplier_vat_id"]}, "reading_conflict"),
    ],
)
def test_warnings_do_not_block_approval(changes, options, issue_code):
    checks = validate_document(make_invoice(**changes), **options)

    assert failed_codes(checks) == {issue_code}
    assert not any(check.blocks_approval for check in checks)


@pytest.mark.parametrize(
    ("changes", "issue_code"),
    [
        ({"supplier": Party()}, "merchant_name_required"),
        ({"issue_date": None}, "transaction_date_required"),
        ({"currency": None}, "currency_required"),
        ({"total_tax": None}, "vat_amount_required"),
        ({"total": None}, "total_amount_required"),
        ({"total": Decimal("61.00")}, "receipt_total_mismatch"),
    ],
)
def test_receipt_errors(changes, issue_code):
    assert failed_codes(validate_document(make_receipt(**changes))) == {issue_code}


def test_receipt_does_not_need_invoice_values():
    names = {check.name for check in validate_document(make_receipt())}

    assert names.isdisjoint(
        {"customer_vat_id", "invoice_number", "purchase_order", "due_date", "duplicate"}
    )


@pytest.mark.parametrize("vat_id", ["NL123456782B90", "NL 123456782B90", "nl123456782b90"])
def test_vat_id_can_have_spaces_and_small_letters(vat_id):
    assert check_vendor_vat_id(vat_id).status == CheckStatus.PASSED


@pytest.mark.parametrize("vat_id", ["", "NL123456789B90", "123456782B90", "GB980780684"])
def test_vat_id_needs_an_eu_format_and_checksum(vat_id):
    assert check_vendor_vat_id(vat_id).issue_code == "vendor_vat_id_invalid"


def test_customer_vat_id_ignores_spaces():
    assert check_customer_vat_id("NL 00449544B01").status == CheckStatus.PASSED


@pytest.mark.parametrize(
    ("total", "status"),
    [
        ("121.00", CheckStatus.PASSED),
        ("121.01", CheckStatus.PASSED),
        ("120.99", CheckStatus.PASSED),
        ("121.02", CheckStatus.FAILED),
        ("120.98", CheckStatus.FAILED),
    ],
)
def test_total_may_differ_by_one_cent(total, status):
    assert check_totals(make_invoice(total=Decimal(total))).status == status


@pytest.mark.parametrize("name", ["subtotal", "total_tax", "total"])
def test_total_is_not_checked_when_an_amount_is_missing(name):
    assert check_totals(make_invoice(**{name: None})).status == CheckStatus.NOT_CHECKED


@pytest.mark.parametrize("amount", ["0", "-0.01"])
def test_total_must_be_positive(amount):
    result = check_amount("total_amount", Decimal(amount))

    assert result.issue_code == "total_amount_not_positive"


def test_due_date_can_be_the_invoice_date():
    day = date(2026, 7, 1)

    assert check_due_date(day, day).status == CheckStatus.PASSED
    assert check_due_date(day, None).status == CheckStatus.NOT_CHECKED


def test_confidence_at_the_limit_is_enough():
    assert check_confidence(0.80).status == CheckStatus.PASSED
    assert check_confidence(None).status == CheckStatus.NOT_CHECKED


def test_conflicts_are_not_checked_without_a_second_reading():
    assert check_conflicts(None).status == CheckStatus.NOT_CHECKED
    assert check_conflicts([]).status == CheckStatus.PASSED
    assert "supplier VAT ID" in check_conflicts(["supplier_vat_id"]).message
