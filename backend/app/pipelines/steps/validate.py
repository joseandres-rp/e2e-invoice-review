from app.invoices.validation import ValidationCheck, validate_document
from app.pipelines.pipeline import PipelineContext, Step
from app.pipelines.steps.extract import ExtractStep
from app.pipelines.steps.normalize import NormalizeStep


class ValidateStep(Step[list[ValidationCheck]]):
    """Apply Northstar's rules, except duplicates: those need the database."""

    name = "validate"
    label = "Checking VAT IDs and totals"
    requires = (ExtractStep, NormalizeStep)

    async def run(self, context: PipelineContext) -> list[ValidationCheck]:
        confidence = context.get(ExtractStep).document_confidence
        return validate_document(context.get(NormalizeStep), confidence)
