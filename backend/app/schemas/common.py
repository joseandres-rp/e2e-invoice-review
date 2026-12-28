from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class Schema(BaseModel):
    model_config = ConfigDict(frozen=True)


class DocumentType(StrEnum):
    INVOICE = "invoice"
    RECEIPT = "receipt"
    OTHER = "other"


class Language(StrEnum):
    """The languages of Northstar's suppliers."""

    ENGLISH = "en"
    DUTCH = "nl"
    GERMAN = "de"
    FRENCH = "fr"


class ExtractedField[T](Schema):
    """One extracted value with the evidence the provider gave for it."""

    value: T | None = None
    confidence: float | None = None
    content: str | None = None


class Money(Schema):
    amount: Decimal
    currency_code: str | None = None


class Address(Schema):
    street_address: str | None = None
    road: str | None = None
    house_number: str | None = None
    postal_code: str | None = None
    city: str | None = None
    country_region: str | None = None


class TaxDetail(Schema):
    amount: ExtractedField[Money]
    rate: ExtractedField[str]
    net_amount: ExtractedField[Money]
    description: ExtractedField[str]
