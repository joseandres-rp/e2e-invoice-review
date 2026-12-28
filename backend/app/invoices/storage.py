"""Original files on the local disk, named after their document ID."""

from pathlib import Path
from uuid import UUID

from app.config import DOCUMENTS_DIR


def document_path(document_id: UUID, extension: str) -> Path:
    return DOCUMENTS_DIR / f"{document_id}{extension}"


def save(document_id: UUID, extension: str, content: bytes) -> Path:
    path = document_path(document_id, extension)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path
