"""HTTP endpoint that runs one document through the pipeline."""

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Self

from fastapi import APIRouter, Request, UploadFile
from pydantic import BaseModel

from app.invoices.upload import read_upload
from app.invoices.validation import ValidationCheck
from app.pipelines.document_classification import DocumentClassification
from app.pipelines.document_processing import process_document
from app.pipelines.ledger_classification import LedgerClassification
from app.pipelines.pipeline import StepResults
from app.pipelines.steps import (
    ClassifyStep,
    ExtractStep,
    LedgerStep,
    NormalizeStep,
    ValidateStep,
)
from app.schemas.financial_document.model import FinancialDocument
from app.schemas.invoice.model import Invoice
from app.schemas.receipt.model import Receipt

router = APIRouter(prefix="/api/documents", tags=["documents"])


class DocumentResponse(BaseModel):
    """The contract with the frontend. For `other`, everything after `classification` is empty."""

    file_name: str
    classification: DocumentClassification
    extracted: Invoice | Receipt | None
    document: FinancialDocument | None
    checks: list[ValidationCheck]
    ledger: LedgerClassification | None

    @classmethod
    def from_results(cls, file_name: str, results: StepResults) -> Self:
        return cls(
            file_name=file_name,
            classification=results.get(ClassifyStep),
            extracted=results.find(ExtractStep),
            document=results.find(NormalizeStep),
            checks=results.find(ValidateStep) or [],
            ledger=results.find(LedgerStep),
        )


@router.post("/process")
async def process(request: Request, file: UploadFile) -> DocumentResponse:
    """Classify, extract, normalize, and check one PDF, PNG, or JPEG of at most 4 MB."""
    content, extension = await read_upload(file)

    # The Azure services read from a path. The folder is deleted when the request ends.
    with TemporaryDirectory() as folder:
        path = Path(folder) / f"document{extension}"
        path.write_bytes(content)
        results = await process_document(
            path, request.app.state.openai, request.app.state.document_intelligence
        )

    return DocumentResponse.from_results(file.filename or path.name, results)
