"""Run one document through the pipeline. The steps are listed in `steps/__init__.py`."""

from app.pipelines.pipeline import Pipeline, PipelineContext, StepResults
from app.pipelines.steps import STEPS
from app.services.azure_document_intelligence import DocumentIntelligenceService
from app.services.azure_foundry import FoundryAgentService

DOCUMENT_PIPELINE = Pipeline(STEPS)


async def process_document(
    content: bytes,
    media_type: str,
    agents: FoundryAgentService,
    document_intelligence: DocumentIntelligenceService,
) -> StepResults:
    context = PipelineContext(content, media_type, agents, document_intelligence)
    return await DOCUMENT_PIPELINE.run(context)
