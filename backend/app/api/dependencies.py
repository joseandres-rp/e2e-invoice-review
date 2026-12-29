"""What endpoints ask for, instead of creating it themselves."""

from typing import Annotated

from fastapi import Depends, Request

from app.documents.service import DocumentService


def get_service(request: Request) -> DocumentService:
    return request.app.state.documents


Service = Annotated[DocumentService, Depends(get_service)]
