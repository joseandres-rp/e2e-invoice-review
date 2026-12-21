"""Azure AI Document Intelligence service.

Callers get `Invoice` and `Receipt` schemas; the mapping lives in `app.schemas`.
"""

from pathlib import Path

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.ai.documentintelligence.models import AnalyzedDocument, AnalyzeDocumentRequest
from azure.core.credentials import AzureKeyCredential

from app.config import Settings, get_settings
from app.schemas.invoice.mapping import to_invoice
from app.schemas.invoice.model import Invoice
from app.schemas.receipt.mapping import to_receipt
from app.schemas.receipt.model import Receipt

PREBUILT_INVOICE_MODEL = "prebuilt-invoice"
PREBUILT_RECEIPT_MODEL = "prebuilt-receipt"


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
        poller = self._client.begin_analyze_document(
            model_id,
            AnalyzeDocumentRequest(bytes_source=document_path.read_bytes()),
        )
        result = poller.result()
        if not result.documents:
            raise ValueError(f"{model_id} found no document in {document_path.name}")
        return result.documents[0]
