"""Combine the two readings of a document. Pure functions.

Document Intelligence is the primary reading. The second one only fills values it missed.
"""

import unicodedata

from pydantic import BaseModel, ValidationError

from app.documents.review.corrections import apply_fields, changed_fields, read_fields
from app.documents.review.fields import ReviewFields, ReviewInput
from app.schemas.financial_document.model import FinancialDocument


class MergedDocument(BaseModel):
    document: FinancialDocument
    second_reading: ReviewFields
    filled_fields: list[str]
    conflicts: list[str]


def merge(primary: FinancialDocument, second_reading: ReviewFields) -> MergedDocument:
    second = _drop_unusable(second_reading)
    before = read_fields(primary)
    missing = {
        name: value for name, value in second if value is not None and getattr(before, name) is None
    }
    document = apply_fields(primary, before.model_copy(update=missing))
    after = read_fields(document)
    return MergedDocument(
        document=document,
        second_reading=second,
        # Not `missing`: a receipt ignores the fields it doesn't have.
        filled_fields=changed_fields(before, after),
        conflicts=find_conflicts(after, second),
    )


def find_conflicts(fields: ReviewFields, second_reading: ReviewFields) -> list[str]:
    """Return the fields where both readings found a value, but not the same one."""
    return [
        name
        for name, second in second_reading
        if second is not None
        and (first := getattr(fields, name)) is not None
        and _comparable(first) != _comparable(second)
    ]


def _drop_unusable(fields: ReviewFields) -> ReviewFields:
    """Drop values that a person could not save either, such as '€' as the currency."""
    values = fields.model_dump()
    try:
        ReviewInput.model_validate(values)
    except ValidationError as error:
        values |= {str(problem["loc"][0]): None for problem in error.errors()}
    return ReviewFields.model_validate(ReviewInput.model_validate(values).model_dump())


def _comparable(value: object) -> object:
    """Ignore capitals, spaces, and punctuation in text."""
    if not isinstance(value, str):
        return value
    text = unicodedata.normalize("NFKC", value).casefold()
    return "".join(character for character in text if character.isalnum())
