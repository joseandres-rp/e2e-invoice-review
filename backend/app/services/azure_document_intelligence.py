"""Azure AI Document Intelligence service.

Callers get `Invoice` and `Receipt` schemas; the mapping lives in `app.schemas`.
"""

import logging
from pathlib import Path

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzedDocument, AnalyzeDocumentRequest
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import AzureError, HttpResponseError

from app.config import Settings, get_settings
from app.errors import AppError, DocumentUnreadableError, ProviderError
from app.schemas.invoice.mapping import to_invoice
from app.schemas.invoice.model import Invoice
from app.schemas.receipt.mapping import to_receipt
from app.schemas.receipt.model import Receipt

PREBUILT_INVOICE_MODEL = "prebuilt-invoice"
PREBUILT_RECEIPT_MODEL = "prebuilt-receipt"

logger = logging.getLogger(__name__)


class DocumentIntelligenceService:
    def __init__(self, settings: Settings | None = None) -> None:
        resolved_settings = settings or get_settings()
        self._client = DocumentIntelligenceClient(
            endpoint=resolved_settings.azure_document_intelligence_endpoint,
            credential=AzureKeyCredential(resolved_settings.azure_document_intelligence_key),
        )

    def analyze_invoice(self, document_path: Path) -> Invoice:
        return to_invoice(self._analyze(PREBUILT_INVOICE_MODEL, document_path))

    def analyze_receipt(self, document_path: Path) -> Receipt:
        return to_receipt(self._analyze(PREBUILT_RECEIPT_MODEL, document_path))

    def _analyze(self, model_id: str, document_path: Path) -> AnalyzedDocument:
        request = AnalyzeDocumentRequest(bytes_source=document_path.read_bytes())
        try:
            result = self._client.begin_analyze_document(model_id, request).result()
        except AzureError as error:
            raise _to_app_error(error) from error
        if not result.documents:
            raise DocumentUnreadableError
        return result.documents[0]


def _to_app_error(error: AzureError) -> AppError:
    status = code = None
    if isinstance(error, HttpResponseError):
        inner = getattr(error.error, "innererror", None) or {}
        status, code = error.status_code, inner.get("code") or getattr(error.error, "code", None)
        if code in ("InvalidContent", "UnsupportedContent"):
            return DocumentUnreadableError()

    logger.error(
        "Document Intelligence failed: %s status=%s code=%s", type(error).__name__, status, code
    )
    return ProviderError()
