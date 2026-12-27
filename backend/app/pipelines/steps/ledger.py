from app.pipelines.ledger_classification import LedgerClassification, classify_ledger
from app.pipelines.pipeline import PipelineContext, Step
from app.pipelines.steps.normalize import NormalizeStep


class LedgerStep(Step[LedgerClassification]):
    """Suggest a general ledger account."""

    name = "ledger"
    label = "Suggesting a ledger account"
    requires = (NormalizeStep,)

    async def run(self, context: PipelineContext) -> LedgerClassification:
        return await classify_ledger(context.get(NormalizeStep), context.openai)
