import json

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_service
from app.config import MAX_UPLOAD_BYTES
from app.documents.events import StepEvent
from app.errors import ApprovalBlockedError, DocumentBlockedError
from app.main import app

DOCUMENT_URL = "/api/documents/00000000-0000-0000-0000-000000000001"


class FakeService:
    def __init__(self) -> None:
        self.uploads: list[tuple[str, int, str]] = []
        self.error: Exception = DocumentBlockedError()

    async def process(self, file_name, content, extension):
        self.uploads.append((file_name, len(content), extension))
        yield StepEvent(name="read")
        raise self.error

    def approve(self, document_id):
        raise ApprovalBlockedError


@pytest.fixture
def service():
    fake = FakeService()
    app.dependency_overrides[get_service] = lambda: fake
    yield fake
    app.dependency_overrides.clear()


@pytest.fixture
def client(service) -> TestClient:
    # Without `with`, the app doesn't start, so it creates no Azure services.
    return TestClient(app)


def upload(client: TestClient, content: bytes):
    return client.post("/api/documents/process", files={"file": ("a.pdf", content)})


@pytest.mark.parametrize(
    ("content", "status", "code"),
    [
        (b"", 422, "invalid_request"),
        (b"MZ not a document", 415, "unsupported_file_type"),
        (b"%PDF-" + b"0" * MAX_UPLOAD_BYTES, 413, "file_too_large"),
    ],
)
def test_wrong_file_is_refused_before_processing(client, service, content, status, code):
    response = upload(client, content)

    assert response.status_code == status
    assert response.json()["code"] == code
    assert service.uploads == []


@pytest.mark.parametrize(
    ("start", "extension"),
    [(b"%PDF-", ".pdf"), (b"\x89PNG\r\n\x1a\n", ".png"), (b"\xff\xd8\xff", ".jpg")],
)
def test_content_decides_the_type_and_the_largest_file_is_accepted(
    client, service, start, extension
):
    upload(client, start.ljust(MAX_UPLOAD_BYTES, b"0"))

    assert service.uploads == [("a.pdf", MAX_UPLOAD_BYTES, extension)]


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (DocumentBlockedError(), "document_blocked"),
        (RuntimeError("private detail"), "internal_error"),
    ],
)
def test_error_while_processing_is_the_last_line(client, service, error, code):
    service.error = error

    response = upload(client, b"%PDF-")

    lines = [json.loads(line) for line in response.text.splitlines()]
    assert [line["event"] for line in lines] == ["step", "error"]
    assert lines[-1]["code"] == code
    assert "private detail" not in response.text


def test_errors_have_one_format(client):
    response = client.post(f"{DOCUMENT_URL}/approve")

    assert response.status_code == 409
    assert response.json() == {
        "code": "approval_blocked",
        "message": ApprovalBlockedError.message,
    }


def test_wrong_input_names_the_value(client):
    response = client.put(
        f"{DOCUMENT_URL}/review",
        json={"fields": {"currency": "euro"}, "ledger_account": "4010"},
    )

    assert response.status_code == 422
    assert response.json() == {
        "code": "invalid_request",
        "message": "Check these values: currency.",
    }


def test_rejection_needs_a_reason(client):
    assert client.post(f"{DOCUMENT_URL}/reject", json={"reason": "  "}).status_code == 422
