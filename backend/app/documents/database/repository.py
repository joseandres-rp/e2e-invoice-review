"""All SQL for processed documents. Values are always sent as query parameters."""

from datetime import UTC, datetime
from uuid import UUID

from app.accounting.catalog import LedgerAccount
from app.documents.database.records import (
    DocumentRecord,
    DocumentSummary,
    ProcessedDocument,
    ReviewStatus,
)
from app.documents.review.fields import ReviewFields
from app.errors import DocumentNotFoundError
from app.schemas.financial_document.model import FinancialDocument
from app.services.azure_sql import AzureSqlService

HISTORY_LIMIT = 100

# The name of the invoice that this one repeats. A rejected invoice doesn't count, so a supplier can
# send a corrected one with the same number. The database compares text without regard to case.
DUPLICATE_OF = """(
    SELECT TOP (1) other.file_name
    FROM dbo.documents AS other
    WHERE other.id <> documents.id
        AND other.document_type = 'invoice' AND documents.document_type = 'invoice'
        AND TRIM(other.supplier_name) = TRIM(documents.supplier_name)
        AND TRIM(other.document_number) = TRIM(documents.document_number)
        AND other.status <> 'rejected' AND documents.status <> 'approved'
        AND (other.processed_at < documents.processed_at OR other.status = 'approved')
    ORDER BY other.processed_at
)"""

SUMMARY_COLUMNS = tuple(name for name in DocumentSummary.model_fields if name != "is_duplicate")
RECORD_COLUMNS = (
    "result",
    "status",
    "corrections",
    "ledger_account",
    "rejection_reason",
    "decided_at",
)


class DocumentRepository:
    def __init__(self, database: AzureSqlService) -> None:
        self._database = database

    def add(self, processed: ProcessedDocument, extension: str, failed_checks: int) -> None:
        values = {
            "id": processed.id,
            "processed_at": processed.processed_at.replace(tzinfo=None),
            "file_name": _shorten(processed.file_name, 255),
            "file_extension": extension,
            "document_type": processed.classification.document_type.value,
            "result": processed.model_dump_json(),
            **_history_values(processed.document, failed_checks),
        }
        columns = ", ".join(values)
        placeholders = ", ".join("?" for _ in values)
        with self._database.connect() as connection:
            connection.execute(
                f"INSERT INTO dbo.documents ({columns}) VALUES ({placeholders})",
                *values.values(),
            )

    def list_recent(self) -> list[DocumentSummary]:
        query = f"""
            SELECT TOP ({HISTORY_LIMIT}) {", ".join(SUMMARY_COLUMNS)}, {DUPLICATE_OF}
            FROM dbo.documents
            ORDER BY processed_at DESC
        """
        with self._database.connect() as connection:
            rows = connection.execute(query).fetchall()
        return [_to_summary(row) for row in rows]

    def get(self, document_id: UUID) -> DocumentRecord:
        row = self._fetch_one(
            f"SELECT {', '.join(RECORD_COLUMNS)}, {DUPLICATE_OF} FROM dbo.documents WHERE id = ?",
            document_id,
        )
        result, status, corrections, ledger_account, rejection_reason, decided_at, duplicate_of = (
            row
        )
        return DocumentRecord(
            processed=ProcessedDocument.model_validate_json(result),
            status=status,
            corrections=corrections and ReviewFields.model_validate_json(corrections),
            ledger_account=ledger_account,
            rejection_reason=rejection_reason,
            decided_at=decided_at and decided_at.replace(tzinfo=UTC),
            duplicate_of=duplicate_of,
        )

    def get_extension(self, document_id: UUID) -> str:
        return self._fetch_one(
            "SELECT file_extension FROM dbo.documents WHERE id = ?", document_id
        )[0]

    def save_review(
        self,
        document_id: UUID,
        corrections: ReviewFields | None,
        ledger_account: LedgerAccount,
        document: FinancialDocument,
        failed_checks: int,
    ) -> bool:
        """Save corrections, unless the document was decided in the meantime."""
        values = {
            "corrections": corrections and corrections.model_dump_json(),
            "ledger_account": ledger_account.value,
            **_history_values(document, failed_checks),
        }
        return self._update(document_id, [ReviewStatus.PENDING], values)

    def decide(
        self,
        document_id: UUID,
        status: ReviewStatus,
        ledger_account: LedgerAccount,
        reason: str | None,
    ) -> bool:
        """Approve or reject, unless the document was decided in the meantime."""
        values = {
            "status": status.value,
            "ledger_account": ledger_account.value,
            "rejection_reason": reason,
            "decided_at": datetime.now(UTC).replace(tzinfo=None),
        }
        return self._update(document_id, [ReviewStatus.PENDING], values)

    def reopen(self, document_id: UUID) -> bool:
        values = {
            "status": ReviewStatus.PENDING.value,
            "rejection_reason": None,
            "decided_at": None,
        }
        return self._update(document_id, [ReviewStatus.APPROVED, ReviewStatus.REJECTED], values)

    def delete(self, document_id: UUID) -> None:
        self._fetch_one("DELETE FROM dbo.documents OUTPUT deleted.id WHERE id = ?", document_id)

    def delete_before(self, moment: datetime) -> int:
        """Delete every document processed before this moment. Return how many."""
        with self._database.connect() as connection:
            cursor = connection.execute(
                "DELETE FROM dbo.documents WHERE processed_at < ?",
                moment.astimezone(UTC).replace(tzinfo=None),
            )
            return cursor.rowcount

    def _update(
        self, document_id: UUID, expected: list[ReviewStatus], values: dict[str, object]
    ) -> bool:
        """Update the row only if it still has an expected status. Return whether it did."""
        assignments = ", ".join(f"{column} = ?" for column in values)
        statuses = ", ".join("?" for _ in expected)
        with self._database.connect() as connection:
            cursor = connection.execute(
                f"UPDATE dbo.documents SET {assignments} WHERE id = ? AND status IN ({statuses})",
                *values.values(),
                document_id,
                *(status.value for status in expected),
            )
            return cursor.rowcount == 1

    def _fetch_one(self, query: str, document_id: UUID) -> tuple:
        with self._database.connect() as connection:
            row = connection.execute(query, document_id).fetchone()
        if row is None:
            raise DocumentNotFoundError
        return tuple(row)


def _history_values(document: FinancialDocument | None, failed_checks: int) -> dict[str, object]:
    """The columns that let the history be listed without reading every result."""
    return {
        "supplier_name": _shorten(document and document.supplier.name, 400),
        "document_number": _shorten(document and document.document_number, 100),
        "issue_date": document and document.issue_date,
        "currency": _shorten(document and document.currency, 10),
        "total": document and document.total,
        "failed_checks": failed_checks,
    }


def _to_summary(row: tuple) -> DocumentSummary:
    *values, duplicate_of = row
    summary = dict(zip(SUMMARY_COLUMNS, values, strict=True))
    summary["processed_at"] = summary["processed_at"].replace(tzinfo=UTC)
    return DocumentSummary(**summary, is_duplicate=duplicate_of is not None)


def _shorten(value: str | None, length: int) -> str | None:
    """Cut text the way SQL Server counts it: in UTF-16 units, so an emoji takes two."""
    if value is None:
        return None
    return value.encode("utf-16-le")[: length * 2].decode("utf-16-le", errors="ignore")
