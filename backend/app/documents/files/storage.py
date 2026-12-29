"""Original files in Blob Storage, named after their document ID."""

from datetime import datetime
from uuid import UUID

from app.documents.files.upload import MEDIA_TYPES
from app.errors import DocumentNotFoundError
from app.services.azure_blob import BlobStorageService


class DocumentStorage:
    def __init__(self, blobs: BlobStorageService) -> None:
        self._blobs = blobs

    def check(self) -> None:
        self._blobs.check()

    def save(self, document_id: UUID, extension: str, content: bytes) -> None:
        self._blobs.save(f"{document_id}{extension}", content, MEDIA_TYPES[extension])

    def read(self, document_id: UUID, extension: str) -> bytes:
        content = self._blobs.read(f"{document_id}{extension}")
        if content is None:
            raise DocumentNotFoundError
        return content

    def delete(self, document_id: UUID, extension: str) -> None:
        self._blobs.delete(f"{document_id}{extension}")

    def list_before(self, moment: datetime) -> list[str]:
        """Return the names of the files saved before this moment."""
        return self._blobs.list_before(moment)

    def delete_files(self, names: list[str]) -> None:
        for name in names:
            self._blobs.delete(name)
