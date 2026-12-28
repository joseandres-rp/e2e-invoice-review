from app.pipelines.pipeline import PipelineContext, Step
from app.pipelines.steps.extract import ExtractStep
from app.schemas.financial_document.mapping import from_invoice, from_receipt
from app.schemas.financial_document.model import FinancialDocument
from app.schemas.invoice.model import Invoice


class NormalizeStep(Step[FinancialDocument]):
    """Turn an invoice or a receipt into one shared shape."""

    name = "normalize"
    label = "Organizing the data"
    requires = (ExtractStep,)

    async def run(self, context: PipelineContext) -> FinancialDocument:
        extracted = context.get(ExtractStep)
        if isinstance(extracted, Invoice):
            return from_invoice(extracted)
        return from_receipt(extracted)
