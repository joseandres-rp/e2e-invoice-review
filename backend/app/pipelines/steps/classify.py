from app.pipelines.document_classification import DocumentClassification, classify_document
from app.pipelines.pipeline import PipelineContext, Step
from app.schemas.common import DocumentType


class ClassifyStep(Step[DocumentClassification]):
    """Decide whether the file is an invoice, a receipt, or something else."""

    name = "classify"
    label = "Detecting the document type"

    async def run(self, context: PipelineContext) -> DocumentClassification:
        return await classify_document(context.document_path, context.openai)

    def should_stop(self, output: DocumentClassification) -> bool:
        return output.document_type == DocumentType.OTHER
