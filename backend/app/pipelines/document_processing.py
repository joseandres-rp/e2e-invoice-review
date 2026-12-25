"""Run one document through the pipeline. The steps are listed in `steps/__init__.py`."""

from pathlib import Path

from app.pipelines.pipeline import Pipeline, PipelineContext, StepResults
from app.pipelines.steps import STEPS
from app.services.azure_document_intelligence import DocumentIntelligenceService
from app.services.azure_openai import OpenAIService

DOCUMENT_PIPELINE = Pipeline(STEPS)


async def process_document(
    document_path: Path,
    openai: OpenAIService,
    document_intelligence: DocumentIntelligenceService,
) -> StepResults:
    context = PipelineContext(document_path, openai, document_intelligence)
    return await DOCUMENT_PIPELINE.run(context)
