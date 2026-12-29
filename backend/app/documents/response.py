"""What the API returns for one document: the contract with the frontend."""

from datetime import datetime

from app.accounting.catalog import LedgerAccount
from app.correction_email.eligibility import find_supplier_issues
from app.documents.database.records import DocumentRecord, ProcessedDocument, ReviewStatus
from app.documents.review.corrections import apply_fields, changed_fields, read_fields
from app.documents.review.fields import ReviewFields
from app.documents.review.merge import find_conflicts
from app.documents.validation.policy import validate_document


class DocumentResponse(ProcessedDocument):
    """`document` and `checks` include the corrections."""

    status: ReviewStatus
    decided_at: datetime | None
    rejection_reason: str | None
    fields: ReviewFields | None
    original_fields: ReviewFields | None
    corrected_fields: list[str]
    conflicts: list[str]
    ledger_account: LedgerAccount | None
    can_approve: bool
    can_request_correction: bool


def build_response(record: DocumentRecord) -> DocumentResponse:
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
