"""The Foundry adapter against a fake server, so the real OpenAI SDK runs too."""

import asyncio
import json

import httpx
import pytest
from openai import AsyncOpenAI
from pydantic import BaseModel

from app.correction_email.draft import agent as correction_email
from app.errors import (
    AgentNotPublishedError,
    DocumentBlockedError,
    DocumentRefusedError,
    DocumentUnreadableError,
    ProviderError,
)
from app.pipelines.document_reading import agent as document_reader
from app.pipelines.ledger_classification import agent as ledger_classifier
from app.services.azure_foundry import (
    AgentDefinition,
    AgentFile,
    FoundryAgentService,
    _fingerprint,
)


class Answer(BaseModel):
    text: str


AGENT = AgentDefinition("example", "Answer the question.", Answer)
OTHER_VERSION = {"version": "9", "metadata": {"fingerprint": "other"}}


class FakeFoundry:
    """Holds the published versions, and gives one prepared answer to every agent call."""

    def __init__(self) -> None:
        self.service = FoundryAgentService()
        self.service._client = AsyncOpenAI(
            base_url="https://example.invalid/openai/v1",
            api_key="example",
            max_retries=0,
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(self._handle)),
        )
        definition = self.service._define(AGENT)
        matching = {"version": "3", "metadata": {"fingerprint": _fingerprint(definition)}}
        self.pages = [{"data": [OTHER_VERSION, matching], "has_more": False}]
        self.answer = message({"type": "output_text", "text": '{"text": "Hi"}', "annotations": []})
        self.lookups: list[httpx.Request] = []
        self.calls: list[dict] = []
        self.published: list[dict] = []

    def run(self, content: str | AgentFile = "Hello") -> Answer:
        return asyncio.run(self.service.run(AGENT, content))

    def _handle(self, request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            self.lookups.append(request)
            if not self.pages:
                return httpx.Response(404, json={"error": {"code": "not_found"}})
            return httpx.Response(200, json=self.pages[len(self.lookups) - 1])
        body = json.loads(request.content)
        if request.url.path.endswith("/versions"):
            self.published.append(body)
            return httpx.Response(200, json={"version": "4"})
        self.calls.append(body)
        return self.answer


def message(part: dict, **changes: object) -> httpx.Response:
    output = {"type": "message", "id": "m", "role": "assistant", "status": "completed"}
    body = {
        "id": "r",
        "object": "response",
        "created_at": 0,
        "model": "example-model",
        "status": "completed",
        "output": [output | {"content": [part]}],
        "parallel_tool_calls": False,
        "tool_choice": "auto",
        "tools": [],
    }
    return httpx.Response(200, json=body | changes)


def failure(status: int, **error: object) -> httpx.Response:
    return httpx.Response(status, json={"error": {"message": "Example", **error}})


@pytest.fixture
def foundry() -> FakeFoundry:
    return FakeFoundry()


def test_calls_the_version_that_matches_the_code(foundry):
    assert foundry.run() == Answer(text="Hi")

    call = foundry.calls[0]
    assert call["agent_reference"] == {
        "type": "agent_reference",
        "name": "example",
        "version": "3",
    }
    assert call["store"] is False


def test_looks_for_the_version_on_every_page(foundry):
    first = {"data": [OTHER_VERSION], "has_more": True, "last_id": "example:9"}
    foundry.pages.insert(0, first)

    foundry.run()

    assert foundry.lookups[1].url.params["after"] == "example:9"
    assert foundry.calls[0]["agent_reference"]["version"] == "3"


@pytest.mark.parametrize("pages", [[], [{"data": [OTHER_VERSION], "has_more": False}]])
def test_never_calls_an_agent_that_differs_from_the_code(foundry, pages):
    foundry.pages = pages

    with pytest.raises(AgentNotPublishedError):
        foundry.run()

    assert foundry.calls == []


def test_sends_text_pdf_and_image_in_their_own_way(foundry):
    for content in ("Hello", AgentFile(b"a", "application/pdf"), AgentFile(b"a", "image/png")):
        foundry.lookups.clear()
        foundry.run(content)

    text, pdf, image = (call["input"][0]["content"][0] for call in foundry.calls)
    assert text == {"type": "input_text", "text": "Hello"}
    assert pdf["type"] == "input_file"
    assert pdf["file_data"] == "data:application/pdf;base64,YQ=="
    assert image["type"] == "input_image"
    assert image["image_url"] == "data:image/png;base64,YQ=="


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (message({"type": "refusal", "refusal": "No."}), DocumentRefusedError),
        (
            message(
                {"type": "output_text", "text": "", "annotations": []},
                status="incomplete",
                incomplete_details={"reason": "content_filter"},
            ),
            DocumentBlockedError,
        ),
        (message({"type": "output_text", "text": "{}", "annotations": []}), ProviderError),
        (failure(400, code="content_filter"), DocumentBlockedError),
        (failure(400, code="invalid_prompt"), DocumentRefusedError),
        (failure(400, code="invalid_value", param="input"), DocumentUnreadableError),
        (failure(400, code="invalid_value", param="model"), ProviderError),
        (failure(429, code="rate_limit"), ProviderError),
        (failure(500), ProviderError),
    ],
)
def test_bad_answers_become_our_own_errors(foundry, answer, expected):
    foundry.answer = answer

    with pytest.raises(expected):
        foundry.run()


def test_publishes_only_a_changed_definition(foundry):
    assert asyncio.run(foundry.service.publish(AGENT)) == ("3", False)
    assert foundry.published == []

    foundry.lookups.clear()
    changed = AgentDefinition("example", "Answer in Dutch.", Answer)
    assert asyncio.run(foundry.service.publish(changed)) == ("4", True)

    sent = foundry.published[0]
    assert sent["definition"]["instructions"] == "Answer in Dutch."
    assert sent["metadata"]["fingerprint"] == _fingerprint(sent["definition"])


def test_fingerprint_changes_with_instructions_format_and_model(foundry):
    class LongerAnswer(BaseModel):
        text: str
        reason: str

    def fingerprint(agent: AgentDefinition) -> str:
        return _fingerprint(foundry.service._define(agent))

    original = fingerprint(AGENT)
    fingerprints = [
        original,
        fingerprint(AgentDefinition("example", "Answer in Dutch.", Answer)),
        fingerprint(AgentDefinition("example", AGENT.instructions, LongerAnswer)),
    ]
    assert fingerprint(AGENT) == original
    foundry.service._model = "another-model"
    fingerprints.append(fingerprint(AGENT))

    assert len(set(fingerprints)) == 4


@pytest.mark.parametrize("agent", [document_reader, ledger_classifier, correction_email])
def test_real_agents_have_a_format_that_openai_accepts(foundry, agent):
    """Strict output needs every field required, nothing extra, and no text patterns."""

    def check(node: object) -> None:
        if isinstance(node, dict):
            assert not isinstance(node.get("pattern"), str)
            if node.get("type") == "object":
                assert node["additionalProperties"] is False
                assert set(node["required"]) == set(node["properties"])
            node = list(node.values())
        if isinstance(node, list):
            for child in node:
                check(child)

    output = foundry.service._define(agent)["text"]["format"]
    assert output["strict"] is True
    check(output["schema"])
