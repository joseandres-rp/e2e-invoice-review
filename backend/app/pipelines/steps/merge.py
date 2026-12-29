from app.documents.review.merge import MergedDocument, merge
from app.pipelines.pipeline import PipelineContext, Step
from app.pipelines.steps.normalize import NormalizeStep
from app.pipelines.steps.read import ReadStep


class MergeStep(Step[MergedDocument]):
    """Fill what Document Intelligence missed, and find where both readings differ."""

    name = "merge"
    label = "Comparing both readings"
    requires = (ReadStep, NormalizeStep)

    async def run(self, context: PipelineContext) -> MergedDocument:
        return merge(context.get(NormalizeStep), context.get(ReadStep).fields)
