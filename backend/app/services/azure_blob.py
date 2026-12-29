"""Azure Blob Storage service: saves, reads, and deletes files, and hides provider errors."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

from azure.core.exceptions import AzureError, HttpResponseError, ResourceNotFoundError
from azure.storage.blob import BlobServiceClient, ContentSettings

from app.config import DOCUMENTS_CONTAINER, Settings, get_settings
from app.errors import StorageUnavailableError
from app.services.azure_credential import get_credential

logger = logging.getLogger(__name__)


class BlobStorageService:
    def __init__(self, settings: Settings | None = None) -> None:
        resolved_settings = settings or get_settings()
        client = BlobServiceClient(
            resolved_settings.azure_storage_endpoint, credential=get_credential()
        )
        self._container = client.get_container_client(DOCUMENTS_CONTAINER)

    def check(self) -> None:
        """Fail if the container can't be reached."""
        with _hide_provider_errors():
            self._container.get_container_properties()

    def save(self, name: str, content: bytes, media_type: str) -> None:
        with _hide_provider_errors():
            self._container.upload_blob(
                name, content, content_settings=ContentSettings(content_type=media_type)
            )

    def read(self, name: str) -> bytes | None:
        """Return the content, or None when the file doesn't exist."""
        with _hide_provider_errors():
            try:
                return self._container.download_blob(name).readall()
            except ResourceNotFoundError as error:
                if error.error_code == "BlobNotFound":
                    return None
                raise

    def list_before(self, moment: datetime) -> list[str]:
        """Return the names of the files created before this moment."""
        with _hide_provider_errors():
            return [
                blob.name for blob in self._container.list_blobs() if blob.creation_time < moment
            ]

    def delete(self, name: str) -> None:
        """Delete the file. It may already be gone."""
        with _hide_provider_errors():
            try:
                self._container.delete_blob(name)
            except ResourceNotFoundError as error:
                if error.error_code != "BlobNotFound":
                    raise


@contextmanager
def _hide_provider_errors() -> Iterator[None]:
    try:
        yield
    except AzureError as error:
        status = error.status_code if isinstance(error, HttpResponseError) else None
        code = getattr(error, "error_code", None)
        logger.error(
            "Blob Storage failed: %s status=%s code=%s", type(error).__name__, status, code
        )
        raise StorageUnavailableError from error
