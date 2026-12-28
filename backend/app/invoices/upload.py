"""Check an uploaded file before it costs an Azure call."""

from fastapi import UploadFile

from app.config import MAX_UPLOAD_BYTES
from app.errors import EmptyFileError, FileTooLargeError, UnsupportedFileTypeError

# The first bytes of a file say what it is. Its name and declared type can be wrong.
SIGNATURES = {
    b"%PDF-": ".pdf",
    b"\x89PNG\r\n\x1a\n": ".png",
    b"\xff\xd8\xff": ".jpg",
}
MEDIA_TYPES = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg"}


async def read_upload(file: UploadFile) -> tuple[bytes, str]:
    """Return the content and the file extension that matches it."""
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if not content:
        raise EmptyFileError
    if len(content) > MAX_UPLOAD_BYTES:
        raise FileTooLargeError
    for signature, extension in SIGNATURES.items():
        if content.startswith(signature):
            return content, extension
    raise UnsupportedFileTypeError
