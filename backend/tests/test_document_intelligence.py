import pytest
from azure.ai.documentintelligence.models import AnalyzedDocument
from azure.core.exceptions import HttpResponseError, ServiceRequestError

from app.errors import DocumentUnreadableError, ProviderError
from app.services.azure_document_intelligence import DocumentIntelligenceService


class FakeClient:
    """Answers like the SDK: a started job whose result is an answer or an error."""

    def __init__(self, answer: list[AnalyzedDocument] | Exception) -> None:
        self.answer = answer

    def begin_analyze_document(self, model_id, request):
        self.model_id, self.content = model_id, request.bytes_source
        return self

    def result(self):
        if isinstance(self.answer, Exception):
            raise self.answer
        self.documents = self.answer
        return self


def make_service(answer: list[AnalyzedDocument] | Exception):
    service = DocumentIntelligenceService()
    service._client = client = FakeClient(answer)
    return service, client


def azure_error(code: str, inner_code: str | None = None) -> HttpResponseError:
    error = HttpResponseError("Example")
    error.status_code = 400
    error.error = type("Error", (), {"code": code, "innererror": {"code": inner_code}})()
    return error


def test_each_document_type_uses_its_own_model():
    service, client = make_service([AnalyzedDocument({"docType": "example", "fields": {}})])

    service.analyze_invoice(b"file")
    assert (client.model_id, client.content) == ("prebuilt-invoice", b"file")
    service.analyze_receipt(b"file")
    assert client.model_id == "prebuilt-receipt"


def test_nothing_found_means_unreadable():
    service, _ = make_service([])

    with pytest.raises(DocumentUnreadableError):
        service.analyze_invoice(b"file")


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (azure_error("InvalidRequest", "InvalidContent"), DocumentUnreadableError),
        (azure_error("UnsupportedContent"), DocumentUnreadableError),
        (azure_error("InvalidRequest", "ModelNotFound"), ProviderError),
        (ServiceRequestError("No connection"), ProviderError),
    ],
)
def test_azure_errors_become_our_own(error, expected):
    service, _ = make_service(error)

    with pytest.raises(expected):
        service.analyze_invoice(b"file")
