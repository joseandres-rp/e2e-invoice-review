"""Deletes the documents of earlier days. Azure runs it every night. Run from `backend/`:

uv run --locked --no-sync python -m app.documents.cleanup
"""

from datetime import UTC, datetime

from app.documents.database.repository import DocumentRepository
from app.documents.files.storage import DocumentStorage
from app.services.azure_blob import BlobStorageService
from app.services.azure_sql import AzureSqlService


def delete_before(moment: datetime) -> None:
    """Delete the results and files from before this moment."""
    storage = DocumentStorage(BlobStorageService())
    file_names = storage.list_before(moment)
    if not file_names:
        # Every document has a file, so there is no reason to wake the database.
        print("Nothing to delete.")
        return

    # The files go last. If something fails, they are still there and the next run tries again.
    print("Connecting. This can take a minute if the database is asleep.")
    deleted = DocumentRepository(AzureSqlService()).delete_before(moment)
    storage.delete_files(file_names)
    print(f"Deleted {deleted} documents and {len(file_names)} files.")


def main() -> None:
    delete_before(datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0))


if __name__ == "__main__":
    main()
