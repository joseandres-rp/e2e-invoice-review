"""Readers that turn Document Intelligence fields into the shared schema types."""

from collections.abc import Callable, Mapping
from datetime import date, time
from decimal import Decimal

from azure.ai.documentintelligence.models import DocumentField

from app.schemas.common import Address, ExtractedField, Money, TaxDetail

type Fields = Mapping[str, DocumentField]


def extracted[T](
    fields: Fields, name: str, read: Callable[[DocumentField], T | None]
) -> ExtractedField[T]:
    field = fields.get(name)
    if field is None:
        return ExtractedField[T]()
    return ExtractedField[T](value=read(field), confidence=field.confidence, content=field.content)


def string_field(fields: Fields, name: str) -> ExtractedField[str]:
    return extracted(fields, name, lambda field: field.value_string)


def phone_field(fields: Fields, name: str) -> ExtractedField[str]:
    return extracted(fields, name, lambda field: field.value_phone_number)


def country_field(fields: Fields, name: str) -> ExtractedField[str]:
    return extracted(fields, name, lambda field: field.value_country_region)


def date_field(fields: Fields, name: str) -> ExtractedField[date]:
    return extracted(fields, name, lambda field: field.value_date)


def time_field(fields: Fields, name: str) -> ExtractedField[time]:
    return extracted(fields, name, lambda field: field.value_time)


def number_field(fields: Fields, name: str) -> ExtractedField[Decimal]:
    return extracted(fields, name, lambda field: _decimal(field.value_number))


def rate_field(fields: Fields, name: str) -> ExtractedField[str]:
    def read(field: DocumentField) -> str | None:
        if field.value_string is not None:
            return field.value_string
        number = _decimal(field.value_number)
        return None if number is None else str(number)

    return extracted(fields, name, read)


def money_field(fields: Fields, name: str) -> ExtractedField[Money]:
    def read(field: DocumentField) -> Money | None:
        currency = field.value_currency
        if currency is None or currency.amount is None:
            return None
        return Money(amount=Decimal(str(currency.amount)), currency_code=currency.currency_code)

    return extracted(fields, name, read)


def address_field(fields: Fields, name: str) -> ExtractedField[Address]:
    def read(field: DocumentField) -> Address | None:
        address = field.value_address
        if address is None:
            return None
        return Address(
            street_address=address.street_address,
            road=address.road,
            house_number=address.house_number,
            postal_code=address.postal_code,
            city=address.city,
            country_region=address.country_region,
        )

    return extracted(fields, name, read)


def object_list[T](fields: Fields, name: str, build: Callable[[Fields], T]) -> list[T]:
    field = fields.get(name)
    if field is None or not field.value_array:
        return []
    return [build(item.value_object or {}) for item in field.value_array]


def tax_detail(fields: Fields) -> TaxDetail:
    return TaxDetail(
        amount=money_field(fields, "Amount"),
        # Invoices return the rate as text ("21 %"); receipts as a number.
        rate=rate_field(fields, "Rate"),
        net_amount=money_field(fields, "NetAmount"),
        description=string_field(fields, "Description"),
    )


def first_currency(*amounts: ExtractedField[Money]) -> str | None:
    for amount in amounts:
        if amount.value is not None and amount.value.currency_code:
            return amount.value.currency_code
    return None


def _decimal(value: float | None) -> Decimal | None:
    return None if value is None else Decimal(str(value))
