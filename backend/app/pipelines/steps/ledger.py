from app.pipelines.ledger_classification import LedgerClassification, classify_ledger
from app.pipelines.pipeline import PipelineContext, Step
from app.pipelines.steps.merge import MergeStep


class LedgerStep(Step[LedgerClassification]):
    """Suggest a general ledger account."""

    name = "ledger"
    label = "Suggesting a ledger account"
    requires = (MergeStep,)

    async def run(self, context: PipelineContext) -> LedgerClassification:
        return await classify_ledger(context.get(MergeStep).document, context.agents)
