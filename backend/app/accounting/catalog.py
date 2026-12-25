"""The fictional Northstar general ledger accounts. Add or change accounts only here."""

from enum import StrEnum
from typing import NamedTuple


class LedgerAccount(StrEnum):
    CLEANING = "4000"
    MAINTENANCE = "4010"
    ELECTRICAL = "4020"
    PLUMBING = "4030"
    SAFETY = "4040"
    EQUIPMENT = "4100"
    FUEL = "4200"
    TRAVEL = "4210"
    OFFICE = "4300"
    OTHER = "4900"


class AccountDetails(NamedTuple):
    name: str
    description: str


LEDGER_CATALOG = {
    LedgerAccount.CLEANING: AccountDetails(
        "Cleaning services", "cleaning of buildings, offices, and windows"
    ),
    LedgerAccount.MAINTENANCE: AccountDetails(
        "Building maintenance and repairs", "general upkeep, repairs, grounds, and gardens"
    ),
    LedgerAccount.ELECTRICAL: AccountDetails(
        "Electrical services", "electrical installation, repair, and lighting"
    ),
    LedgerAccount.PLUMBING: AccountDetails(
        "Plumbing and water services", "plumbing, drains, and water systems"
    ),
    LedgerAccount.SAFETY: AccountDetails(
        "Safety and inspections", "lift, fire, and other safety checks and certification"
    ),
    LedgerAccount.EQUIPMENT: AccountDetails(
        "Equipment and tools", "buying or renting equipment, machines, and tools"
    ),
    LedgerAccount.FUEL: AccountDetails(
        "Vehicle fuel", "petrol, diesel, and charging of electric vehicles"
    ),
    LedgerAccount.TRAVEL: AccountDetails(
        "Travel and transport", "parking, tolls, public transport, taxis, and hotels"
    ),
    LedgerAccount.OFFICE: AccountDetails(
        "Office supplies and software", "stationery, IT, software, and subscriptions"
    ),
    LedgerAccount.OTHER: AccountDetails(
        "Other expenses (needs review)",
        "nothing else clearly fits",
    ),
}
