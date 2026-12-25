from app.invoices.validation import ValidationCheck, validate_document
from app.pipelines.pipeline import PipelineContext, Step
from app.pipelines.steps.normalize import NormalizeStep


class ValidateStep(Step[list[ValidationCheck]]):
    """Check VAT ID formats and totals offline."""

    name = "validate"
    requires = (NormalizeStep,)

    async def run(self, context: PipelineContext) -> list[ValidationCheck]:
        return validate_document(context.get(NormalizeStep))
