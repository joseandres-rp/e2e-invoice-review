from datetime import date
from decimal import Decimal

import pytest

from app.documents.review.corrections import read_fields
from app.documents.review.fields import ReviewFields
from app.documents.review.merge import find_conflicts, merge
from app.schemas.financial_document.model import Party
from tests.examples import make_invoice, make_receipt


def test_primary_reading_is_never_replaced():
    primary = make_invoice()
    second = ReviewFields(
        supplier_name="Another supplier", document_number="X", total=Decimal("999.00")
    )

    merged = merge(primary, second)

    assert merged.document == primary
    assert merged.filled_fields == []
    assert merged.conflicts == ["supplier_name", "document_number", "total"]


def test_second_reading_fills_what_is_missing():
    primary = make_invoice(purchase_order=None, due_date=None, customer=None)
    second = ReviewFields(
        purchase_order="PO-7", due_date=date(2026, 8, 1), customer_name="Northstar"
    )

    merged = merge(primary, second)

    assert merged.document.purchase_order == "PO-7"
    assert merged.document.due_date == date(2026, 8, 1)
    assert merged.document.customer == Party(name="Northstar")
    assert merged.filled_fields == ["customer_name", "due_date", "purchase_order"]
    assert merged.conflicts == []


def test_value_that_both_missed_stays_empty():
    merged = merge(make_invoice(purchase_order=None), ReviewFields())

    assert merged.document.purchase_order is None
    assert merged.filled_fields == []


def test_receipt_is_not_given_invoice_values():
    merged = merge(make_receipt(), ReviewFields(document_number="1", customer_name="Maya"))

    assert merged.document == make_receipt()
    assert merged.filled_fields == []


@pytest.mark.parametrize(
    ("name", "unusable"),
    [
        ("currency", "€"),
        ("total", Decimal("1.005")),
        ("document_number", "9" * 101),
        ("supplier_name", "  "),
    ],
)
def test_unusable_value_is_dropped_and_the_others_are_kept(name, unusable):
    primary = make_invoice(
        supplier=Party(), document_number=None, currency=None, total=None, purchase_order=None
    )
    second = ReviewFields(**{name: unusable}, purchase_order="PO-7")

    merged = merge(primary, second)

    assert getattr(read_fields(merged.document), name) is None
    assert merged.filled_fields == ["purchase_order"]


def test_conflicts_ignore_how_a_value_is_written():
    first = ReviewFields(
        supplier_name="Lumière Technique S.A.S.",
        supplier_vat_id="NL 123456782B90",
        total=Decimal("121.0"),
    )
    second = ReviewFields(
        supplier_name="LUMIÈRE TECHNIQUE SAS",
        supplier_vat_id="nl123456782b90",
        total=Decimal("121.00"),
    )

    assert find_conflicts(first, second) == []


def test_missing_value_is_not_a_conflict():
    found, missing = ReviewFields(document_number="1"), ReviewFields()

    assert find_conflicts(found, missing) == []
    assert find_conflicts(missing, found) == []
