from app.documents.validation.models import ValidationCheck
from app.documents.validation.policy import validate_document
from app.pipelines.pipeline import PipelineContext, Step
from app.pipelines.steps.extract import ExtractStep
from app.pipelines.steps.merge import MergeStep


class ValidateStep(Step[list[ValidationCheck]]):
    """Apply Northstar's rules, except duplicates: those need the database."""

    name = "validate"
    label = "Checking VAT IDs and totals"
    requires = (ExtractStep, MergeStep)

    async def run(self, context: PipelineContext) -> list[ValidationCheck]:
        confidence = context.get(ExtractStep).document_confidence
        merged = context.get(MergeStep)
        return validate_document(merged.document, confidence, conflicts=merged.conflicts)
