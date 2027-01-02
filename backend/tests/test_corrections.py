from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.documents.review.corrections import apply_fields, changed_fields, read_fields
from app.documents.review.fields import ReviewFields, ReviewInput
from tests.examples import make_invoice, make_receipt


def test_applying_the_same_values_changes_nothing():
    for document in (make_invoice(), make_receipt()):
        assert apply_fields(document, read_fields(document)) == document


def test_corrections_reach_the_document():
    fields = read_fields(make_invoice()).model_copy(
        update={"supplier_vat_id": "FR40303265045", "total": Decimal("121.50")}
    )

    corrected = apply_fields(make_invoice(), fields)

    assert corrected.supplier.vat_id == "FR40303265045"
    assert corrected.total == Decimal("121.50")
    assert changed_fields(read_fields(make_invoice()), fields) == ["supplier_vat_id", "total"]


def test_value_can_be_cleared():
    fields = read_fields(make_invoice()).model_copy(update={"purchase_order": None})

    assert apply_fields(make_invoice(), fields).purchase_order is None


def test_receipt_ignores_invoice_values():
    fields = read_fields(make_receipt()).model_copy(
        update={"supplier_vat_id": "FR40303265045", "document_number": "1", "supplier_name": "Shop"}
    )

    corrected = apply_fields(make_receipt(), fields)

    assert corrected.supplier.name == "Shop"
    assert corrected.supplier.vat_id is None
    assert corrected.document_number is None


def test_typed_text_is_trimmed_and_blank_becomes_empty():
    typed = ReviewInput.model_validate({"supplier_name": " Shop ", "issue_date": "", "total": " "})

    assert typed.supplier_name == "Shop"
    assert typed.issue_date is None
    assert typed.total is None


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("currency", "eur"),
        ("currency", "EURO"),
        ("total", "1.005"),
        ("total", "abc"),
        ("issue_date", "31-12-2026"),
        ("supplier_name", "a" * 401),
        ("document_number", "a" * 101),
    ],
)
def test_typed_values_are_checked(name, value):
    with pytest.raises(ValidationError):
        ReviewInput.model_validate({name: value})


def test_saved_corrections_can_be_read_back():
    fields = read_fields(make_invoice())

    assert ReviewFields.model_validate_json(fields.model_dump_json()) == fields
