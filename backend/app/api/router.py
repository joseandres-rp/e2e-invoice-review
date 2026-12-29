"""Every endpoint of the API, one file per address."""

from fastapi import APIRouter

from app.api import documents, health, ledger_accounts

api_router = APIRouter()
api_router.include_router(documents.router)  # /api/documents
api_router.include_router(ledger_accounts.router)  # /api/ledger-accounts
api_router.include_router(health.router)  # /health
