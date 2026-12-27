"""HTTP endpoints for processing documents and for their history."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, UploadFile
from fastapi.responses import FileResponse

from app.invoices.models import DocumentResponse, DocumentSummary
from app.invoices.service import DocumentService
from app.invoices.upload import read_upload

router = APIRouter(prefix="/api/documents", tags=["documents"])


def get_service(request: Request) -> DocumentService:
    return request.app.state.documents


Service = Annotated[DocumentService, Depends(get_service)]


@router.post("/process")
async def process(file: UploadFile, service: Service) -> DocumentResponse:
    """Classify, extract, normalize, check, and save one PDF, PNG, or JPEG of at most 4 MB."""
    content, extension = await read_upload(file)
    return await service.process(file.filename or f"document{extension}", content, extension)


@router.get("")
def list_documents(service: Service) -> list[DocumentSummary]:
    """List the most recently processed documents, newest first."""
    return service.list_recent()


@router.get("/{document_id}")
def get_document(document_id: UUID, service: Service) -> DocumentResponse:
    return service.get(document_id)


@router.get("/{document_id}/file")
def get_document_file(document_id: UUID, service: Service) -> FileResponse:
    """Return the original file, to show in the browser."""
    return FileResponse(
        service.get_file(document_id), headers={"X-Content-Type-Options": "nosniff"}
    )


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: UUID, service: Service) -> None:
    """Delete the saved result and the original file. This can't be undone."""
    service.delete(document_id)
