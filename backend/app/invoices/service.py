"""The document workflow: process, save, list, review, decide, and delete."""

import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.accounting.catalog import LedgerAccount
from app.correction_email.draft import CorrectionEmail, draft_correction_email
from app.correction_email.eligibility import find_supplier_issues
from app.errors import (
    ApprovalBlockedError,
    NothingToCorrectError,
    NotReviewableError,
    StatusChangedError,
)
from app.invoices.merge import find_conflicts
from app.invoices.models import (
    DocumentRecord,
    DocumentResponse,
    DocumentSummary,
    DoneEvent,
    ProcessedDocument,
    ProcessingEvent,
    ReviewStatus,
    StepEvent,
    StepInfo,
    StepsEvent,
)
from app.invoices.repository import DocumentRepository
from app.invoices.review import ReviewInput, apply_fields, changed_fields, read_fields
from app.invoices.storage import DocumentStorage
from app.invoices.upload import MEDIA_TYPES
from app.invoices.validation import validate_document
from app.pipelines.document_processing import DOCUMENT_PIPELINE
from app.pipelines.pipeline import PipelineContext, StepResults
from app.pipelines.steps import (
    ExtractStep,
    LedgerStep,
    MergeStep,
    ReadStep,
    ValidateStep,
)
from app.schemas.common import Language
from app.services.azure_blob import BlobStorageService
from app.services.azure_document_intelligence import DocumentIntelligenceService
from app.services.azure_foundry import FoundryAgentService
from app.services.azure_sql import AzureSqlService

CONNECT = StepInfo(name="connect", label="Connecting to the database and storage")
SAVE = StepInfo(name="save", label="Saving the result")


class DocumentService:
    def __init__(
        self,
        database: AzureSqlService,
        blobs: BlobStorageService,
        agents: FoundryAgentService,
        document_intelligence: DocumentIntelligenceService,
    ) -> None:
        self._database = database
        self._repository = DocumentRepository(database)
        self._storage = DocumentStorage(blobs)
        self._agents = agents
        self._document_intelligence = document_intelligence

    async def process(
        self, file_name: str, content: bytes, extension: str
    ) -> AsyncIterator[ProcessingEvent]:
        """Process and save one document, reporting each step as it starts."""
        pipeline_steps = [StepInfo(name=s.name, label=s.label) for s in DOCUMENT_PIPELINE.steps]
        yield StepsEvent(steps=[CONNECT, *pipeline_steps, SAVE])

        # First, so a sleeping database or unreachable storage never wastes the paid calls.
        yield StepEvent(name=CONNECT.name)
        await asyncio.gather(
            asyncio.to_thread(self._database.check), asyncio.to_thread(self._storage.check)
        )

        context = PipelineContext(
            content, MEDIA_TYPES[extension], self._agents, self._document_intelligence
        )
        async for step in DOCUMENT_PIPELINE.stream(context):
            yield StepEvent(name=step.name)

        yield StepEvent(name=SAVE.name)
        processed = _to_processed(uuid4(), file_name, context.results)
        # In one thread, so it always finishes, even when the user goes away.
        await asyncio.to_thread(self._save, processed, extension, content)
        yield DoneEvent(document=await asyncio.to_thread(self.get, processed.id))

    def list_recent(self) -> list[DocumentSummary]:
        return self._repository.list_recent()

    def get(self, document_id: UUID) -> DocumentResponse:
        return _to_response(self._repository.get(document_id))

    def get_file(self, document_id: UUID) -> tuple[bytes, str]:
        """Return the original file and its media type."""
        extension = self._repository.get_extension(document_id)
        return self._storage.read(document_id, extension), MEDIA_TYPES[extension]

    def save_review(
        self, document_id: UUID, fields: ReviewInput, ledger_account: LedgerAccount
    ) -> DocumentResponse:
        record = self._repository.get(document_id)
        original = record.processed.document
        if original is None:
            raise NotReviewableError

        corrected = apply_fields(original, fields)
        current = read_fields(corrected)
        is_changed = bool(changed_fields(read_fields(original), current))
        # The history marks duplicates itself, because they can appear and disappear later.
        preview = record.model_copy(update={"corrections": current, "duplicate_of": None})
        errors = sum(check.blocks_approval for check in _to_response(preview).checks)
        saved = self._repository.save_review(
            document_id, current if is_changed else None, ledger_account, corrected, errors
        )
        return self._get_after(saved, document_id)

    def approve(self, document_id: UUID) -> DocumentResponse:
        response = self.get(document_id)
        if response.ledger_account is None:
            raise NotReviewableError
        if response.status == ReviewStatus.PENDING and not response.can_approve:
            raise ApprovalBlockedError
        saved = self._repository.decide(
            document_id, ReviewStatus.APPROVED, response.ledger_account, None
        )
        return self._get_after(saved, document_id)

    def reject(self, document_id: UUID, reason: str) -> DocumentResponse:
        response = self.get(document_id)
        if response.ledger_account is None:
            raise NotReviewableError
        saved = self._repository.decide(
            document_id, ReviewStatus.REJECTED, response.ledger_account, reason
        )
        return self._get_after(saved, document_id)

    def reopen(self, document_id: UUID) -> DocumentResponse:
        return self._get_after(self._repository.reopen(document_id), document_id)

    async def draft_correction_email(
        self, document_id: UUID, language: Language
    ) -> CorrectionEmail:
        """Write an email to the supplier. It is not saved or sent."""
        response = await asyncio.to_thread(self.get, document_id)
        if not response.can_request_correction or response.fields is None:
            raise NothingToCorrectError
        issues = find_supplier_issues(response.classification.document_type, response.checks)
        return await draft_correction_email(response.fields, issues, language, self._agents)

    def delete(self, document_id: UUID) -> None:
        # The file goes first. If a step fails, the document stays listed and can be deleted again.
        self._storage.delete(document_id, self._repository.get_extension(document_id))
        self._repository.delete(document_id)

    def _save(self, processed: ProcessedDocument, extension: str, content: bytes) -> None:
        errors = sum(check.blocks_approval for check in processed.checks)
        self._storage.save(processed.id, extension, content)
        try:
            self._repository.add(processed, extension, errors)
        except Exception:
            # Nothing was saved, so don't leave the file behind.
            self._storage.delete(processed.id, extension)
            raise

    def _get_after(self, saved: bool, document_id: UUID) -> DocumentResponse:
        response = self.get(document_id)
        if not saved:
            raise StatusChangedError
        return response


def _to_processed(document_id: UUID, file_name: str, results: StepResults) -> ProcessedDocument:
    now = datetime.now(UTC)
    merged = results.find(MergeStep)
    return ProcessedDocument(
        id=document_id,
        # The database keeps milliseconds.
        processed_at=now.replace(microsecond=now.microsecond // 1000 * 1000),
        file_name=file_name,
        classification=results.get(ReadStep),
        extracted=results.find(ExtractStep),
        document=merged and merged.document,
        second_reading=merged and merged.second_reading,
        filled_fields=merged.filled_fields if merged else [],
        checks=results.find(ValidateStep) or [],
        ledger=results.find(LedgerStep),
    )


def _to_response(record: DocumentRecord) -> DocumentResponse:
    """Combine what the pipeline found with the corrections, and check the result again."""
    processed = record.processed
    document, original, fields = processed.document, None, None
    corrected, conflicts, checks = [], [], []
    if document is not None:
        original = fields = read_fields(document)
        if record.corrections is not None:
            fields = record.corrections
            document = apply_fields(document, fields)
        corrected = changed_fields(original, fields)
        confidence = processed.extracted and processed.extracted.document_confidence
        second = processed.second_reading
        if second is not None:
            # A person has already decided about a corrected value.
            conflicts = [c for c in find_conflicts(original, second) if c not in corrected]
        checks = validate_document(
            document, confidence, record.duplicate_of, conflicts if second else None
        )

    return DocumentResponse(
        **processed.model_copy(update={"document": document, "checks": checks}).__dict__,
        status=record.status,
        decided_at=record.decided_at,
        rejection_reason=record.rejection_reason,
        fields=fields,
        original_fields=original,
        corrected_fields=corrected,
        conflicts=conflicts,
        ledger_account=record.ledger_account or (processed.ledger and processed.ledger.account),
        can_approve=record.status == ReviewStatus.PENDING
        and document is not None
        and not any(check.blocks_approval for check in checks),
        can_request_correction=record.status != ReviewStatus.APPROVED
        and bool(find_supplier_issues(processed.classification.document_type, checks)),
    )
