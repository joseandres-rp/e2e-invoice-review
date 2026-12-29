"""HTTP endpoint for the general ledger accounts a reviewer can choose from."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.accounting.catalog import LEDGER_CATALOG, LedgerAccount

router = APIRouter(prefix="/api/ledger-accounts", tags=["accounting"])


class LedgerAccountResponse(BaseModel):
    code: LedgerAccount
    name: str
    description: str


@router.get("")
def list_ledger_accounts() -> list[LedgerAccountResponse]:
    """List the accounts a reviewer can choose from."""
    return [
        LedgerAccountResponse(code=code, name=details.name, description=details.description)
        for code, details in LEDGER_CATALOG.items()
    ]
