from app.pipelines.document_reading import DocumentReading, read_document
from app.pipelines.pipeline import PipelineContext, Step
from app.schemas.common import DocumentType


class ReadStep(Step[DocumentReading]):
    """Detect the document type and read the values, independently of Document Intelligence."""

    name = "read"
    label = "Reading the document"

    async def run(self, context: PipelineContext) -> DocumentReading:
        return await read_document(context.content, context.media_type, context.openai)

    def should_stop(self, output: DocumentReading) -> bool:
        return output.document_type == DocumentType.OTHER
