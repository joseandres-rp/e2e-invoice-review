import asyncio

from app.pipelines.pipeline import PipelineContext, Step
from app.pipelines.steps.classify import ClassifyStep
from app.schemas.common import DocumentType
from app.schemas.invoice.model import Invoice
from app.schemas.receipt.model import Receipt


class ExtractStep(Step[Invoice | Receipt]):
    """Read the document with the matching Document Intelligence model."""

    name = "extract"
    label = "Extracting the details"
    requires = (ClassifyStep,)

    async def run(self, context: PipelineContext) -> Invoice | Receipt:
        if context.get(ClassifyStep).document_type == DocumentType.INVOICE:
            analyze = context.document_intelligence.analyze_invoice
        else:
            analyze = context.document_intelligence.analyze_receipt
        # Document Intelligence calls block, so they run in a thread.
        return await asyncio.to_thread(analyze, context.document_path)
