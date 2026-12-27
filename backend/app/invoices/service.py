"""The document workflow: process, save, list, open, and delete."""

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from app.errors import DocumentNotFoundError
from app.invoices import storage
from app.invoices.models import DocumentResponse, DocumentSummary
from app.invoices.repository import DocumentRepository
from app.pipelines.document_processing import process_document
from app.pipelines.steps import (
    ClassifyStep,
    ExtractStep,
    LedgerStep,
    NormalizeStep,
    ValidateStep,
)
from app.services.azure_document_intelligence import DocumentIntelligenceService
from app.services.azure_openai import OpenAIService
from app.services.azure_sql import AzureSqlService


class DocumentService:
    def __init__(
        self,
        database: AzureSqlService,
        openai: OpenAIService,
        document_intelligence: DocumentIntelligenceService,
    ) -> None:
        self._database = database
        self._repository = DocumentRepository(database)
        self._openai = openai
        self._document_intelligence = document_intelligence

    async def process(self, file_name: str, content: bytes, extension: str) -> DocumentResponse:
        # First, so a sleeping or unreachable database never wastes the paid calls.
        await asyncio.to_thread(self._database.check)

        document_id = uuid4()
        path = storage.save(document_id, extension, content)
        try:
            results = await process_document(path, self._openai, self._document_intelligence)
            now = datetime.now(UTC)
            response = DocumentResponse(
                id=document_id,
                # The database keeps milliseconds.
                processed_at=now.replace(microsecond=now.microsecond // 1000 * 1000),
                file_name=file_name,
                classification=results.get(ClassifyStep),
                extracted=results.find(ExtractStep),
                document=results.find(NormalizeStep),
                checks=results.find(ValidateStep) or [],
                ledger=results.find(LedgerStep),
            )
            await asyncio.to_thread(self._repository.add, response, extension)
        except BaseException:
            # Nothing was saved, so don't leave the file behind.
            path.unlink(missing_ok=True)
            raise
        return response

    def list_recent(self) -> list[DocumentSummary]:
        return self._repository.list_recent()

    def get(self, document_id: UUID) -> DocumentResponse:
        return self._repository.get(document_id)

    def get_file(self, document_id: UUID) -> Path:
        path = storage.document_path(document_id, self._repository.get_extension(document_id))
        if not path.is_file():
            raise DocumentNotFoundError
        return path

    def delete(self, document_id: UUID) -> None:
        extension = self._repository.delete(document_id)
        storage.document_path(document_id, extension).unlink(missing_ok=True)
