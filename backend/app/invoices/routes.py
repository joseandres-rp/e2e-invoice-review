"""HTTP endpoints for processing, reviewing, and deciding on documents."""

import logging
from collections.abc import AsyncIterator
from contextlib import aclosing
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response, UploadFile
from fastapi.responses import StreamingResponse

from app.correction_email.draft import CorrectionEmail
from app.errors import AppError
from app.invoices.models import (
    CorrectionEmailRequest,
    DocumentResponse,
    DocumentSummary,
    ErrorEvent,
    ProcessingEvent,
    RejectRequest,
    ReviewRequest,
)
from app.invoices.service import DocumentService
from app.invoices.upload import read_upload

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/documents", tags=["documents"])


def get_service(request: Request) -> DocumentService:
    return request.app.state.documents


Service = Annotated[DocumentService, Depends(get_service)]


@router.post("/process")
async def process(file: UploadFile, service: Service) -> StreamingResponse:
    """Process and save one PDF, PNG, or JPEG of at most 4 MB.

    Returns one JSON object per line: `steps`, a `step` as each one starts, then `done` with the
    document or `error`. A wrong file is refused before this starts, with a normal error response.
    """
    content, extension = await read_upload(file)
    events = service.process(file.filename or f"document{extension}", content, extension)
    return StreamingResponse(_to_lines(events), media_type="application/x-ndjson")


async def _to_lines(events: AsyncIterator[ProcessingEvent]) -> AsyncIterator[str]:
    # The status code is already sent, so an error is reported as the last line.
    async with aclosing(events):
        try:
            async for event in events:
                yield event.model_dump_json() + "\n"
        except AppError as error:
            yield ErrorEvent(code=error.code, message=error.message).model_dump_json() + "\n"
        except Exception:
            logger.exception("Processing failed")
            yield ErrorEvent(code=AppError.code, message=AppError.message).model_dump_json() + "\n"


@router.get("")
def list_documents(service: Service) -> list[DocumentSummary]:
    """List the most recently processed documents, newest first."""
    return service.list_recent()


@router.get("/{document_id}")
def get_document(document_id: UUID, service: Service) -> DocumentResponse:
    return service.get(document_id)


@router.get("/{document_id}/file")
def get_document_file(document_id: UUID, service: Service) -> Response:
    """Return the original file, to show in the browser."""
    content, media_type = service.get_file(document_id)
    return Response(content, media_type=media_type, headers={"X-Content-Type-Options": "nosniff"})


@router.put("/{document_id}/review")
def save_review(document_id: UUID, review: ReviewRequest, service: Service) -> DocumentResponse:
    """Save the corrected values and the ledger account, and run the checks again."""
    return service.save_review(document_id, review.fields, review.ledger_account)


@router.post("/{document_id}/approve")
def approve(document_id: UUID, service: Service) -> DocumentResponse:
    """Approve the document, unless an error remains."""
    return service.approve(document_id)


@router.post("/{document_id}/reject")
def reject(document_id: UUID, body: RejectRequest, service: Service) -> DocumentResponse:
    return service.reject(document_id, body.reason)


@router.post("/{document_id}/reopen")
def reopen(document_id: UUID, service: Service) -> DocumentResponse:
    """Undo a decision. The corrections are kept."""
    return service.reopen(document_id)


@router.post("/{document_id}/correction-email")
async def draft_correction_email(
    document_id: UUID, body: CorrectionEmailRequest, service: Service
) -> CorrectionEmail:
    """Draft an email that asks the supplier for a corrected invoice. Nothing is sent or saved."""
    return await service.draft_correction_email(document_id, body.language)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: UUID, service: Service) -> None:
    """Delete the saved result and the original file. This can't be undone."""
    service.delete(document_id)
