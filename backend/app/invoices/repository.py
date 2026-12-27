"""All SQL for processed documents. Values are always sent as query parameters."""

from datetime import UTC
from uuid import UUID

from app.errors import DocumentNotFoundError
from app.invoices.models import DocumentResponse, DocumentSummary
from app.services.azure_sql import AzureSqlService

HISTORY_LIMIT = 100
SUMMARY_COLUMNS = tuple(DocumentSummary.model_fields)


class DocumentRepository:
    def __init__(self, database: AzureSqlService) -> None:
        self._database = database

    def add(self, response: DocumentResponse, extension: str) -> None:
        document = response.document
        values = {
            "id": response.id,
            "processed_at": response.processed_at.replace(tzinfo=None),
            "file_name": _shorten(response.file_name, 255),
            "file_extension": extension,
            "document_type": response.classification.document_type.value,
            "supplier_name": _shorten(document and document.supplier.name, 400),
            "document_number": _shorten(document and document.document_number, 100),
            "issue_date": document and document.issue_date,
            "currency": _shorten(document and document.currency, 10),
            "total": document and document.total,
            "failed_checks": response.failed_checks,
            "result": response.model_dump_json(),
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
            SELECT TOP ({HISTORY_LIMIT}) {", ".join(SUMMARY_COLUMNS)}
            FROM dbo.documents
            ORDER BY processed_at DESC
        """
        with self._database.connect() as connection:
            rows = connection.execute(query).fetchall()
        summaries = [dict(zip(SUMMARY_COLUMNS, row, strict=True)) for row in rows]
        for summary in summaries:
            summary["processed_at"] = summary["processed_at"].replace(tzinfo=UTC)
        return [DocumentSummary.model_validate(summary) for summary in summaries]

    def get(self, document_id: UUID) -> DocumentResponse:
        return DocumentResponse.model_validate_json(self._get_value("result", document_id))

    def get_extension(self, document_id: UUID) -> str:
        return self._get_value("file_extension", document_id)

    def delete(self, document_id: UUID) -> str:
        """Delete the row and return the extension of its file."""
        with self._database.connect() as connection:
            row = connection.execute(
                "DELETE FROM dbo.documents OUTPUT deleted.file_extension WHERE id = ?", document_id
            ).fetchone()
        if row is None:
            raise DocumentNotFoundError
        return row[0]

    def _get_value(self, column: str, document_id: UUID) -> str:
        with self._database.connect() as connection:
            row = connection.execute(
                f"SELECT {column} FROM dbo.documents WHERE id = ?", document_id
            ).fetchone()
        if row is None:
            raise DocumentNotFoundError
        return row[0]


def _shorten(value: str | None, length: int) -> str | None:
    """Cut text the way SQL Server counts it: in UTF-16 units, so an emoji takes two."""
    if value is None:
        return None
    return value.encode("utf-16-le")[: length * 2].decode("utf-16-le", errors="ignore")
