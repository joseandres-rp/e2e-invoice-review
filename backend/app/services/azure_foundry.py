"""Foundry agent service: publishes the agents defined in this repository and calls them."""

import asyncio
import base64
import hashlib
import json
import logging
from dataclasses import dataclass
from typing import Any

from azure.core.exceptions import ClientAuthenticationError
from azure.identity import get_bearer_token_provider
from openai import APIStatusError, AsyncOpenAI, OpenAIError, pydantic_function_tool
from openai.types.responses import Response
from pydantic import BaseModel, ValidationError

from app.config import AgentSettings, get_settings
from app.errors import (
    AgentNotPublishedError,
    AppError,
    DocumentBlockedError,
    DocumentRefusedError,
    DocumentUnreadableError,
    ProviderError,
)
from app.services.azure_credential import get_credential

TOKEN_SCOPE = "https://ai.azure.com/.default"
API_VERSION = {"api-version": "v1"}

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AgentDefinition[Output: BaseModel]:
    """An agent as this code expects it. Publish it again after changing anything."""

    name: str
    instructions: str
    output_type: type[Output]


@dataclass(frozen=True)
class AgentFile:
    """A PDF or image for an agent to read."""

    content: bytes
    media_type: str


class FoundryAgentService:
    """Every published version carries a fingerprint of its definition.

    The app calls the version that matches its own code. Publishing a change therefore never affects
    an app that is already running.
    """

    def __init__(self, settings: AgentSettings | None = None) -> None:
        resolved_settings = settings or get_settings()
        get_token = get_bearer_token_provider(get_credential(), TOKEN_SCOPE)

        async def get_token_in_thread() -> str:
            # Signing in blocks. The token is kept and only renewed shortly before it expires.
            return await asyncio.to_thread(get_token)

        self._project = resolved_settings.foundry_project_endpoint.rstrip("/")
        self._model = resolved_settings.azure_openai_deployment
        # The project's address, not the agent's own: that one silently answers with the latest
        # version when the requested one does not exist.
        self._client = AsyncOpenAI(
            base_url=f"{self._project}/openai/v1", api_key=get_token_in_thread
        )
        self._versions: dict[AgentDefinition, str] = {}

    async def run[Output: BaseModel](
        self, agent: AgentDefinition[Output], content: str | AgentFile
    ) -> Output:
        try:
            version = self._versions.get(agent) or await self._find_version(agent)
            if version is None:
                logger.error("Agent %s has no version for this code. Publish it.", agent.name)
                raise AgentNotPublishedError
            self._versions[agent] = version
            response = await self._client.responses.create(
                input=[{"role": "user", "content": [_to_input(content)]}],
                # Foundry would otherwise keep the conversation for 60 days.
                store=False,
                extra_body={
                    "agent_reference": {
                        "type": "agent_reference",
                        "name": agent.name,
                        "version": version,
                    }
                },
            )
        except (OpenAIError, ClientAuthenticationError) as error:
            # The version may have been deleted, so look it up again next time.
            self._versions.pop(agent, None)
            raise _to_app_error(error) from error
        return _read_output(agent, response)

    async def publish(self, agent: AgentDefinition) -> tuple[str, bool]:
        """Return the version for this definition, and whether it is new."""
        if version := await self._find_version(agent):
            return version, False
        definition = self._define(agent)
        created: Any = await self._client.post(
            self._versions_url(agent),
            body={"definition": definition, "metadata": {"fingerprint": _fingerprint(definition)}},
            options={"params": API_VERSION},
            cast_to=object,
        )
        return created["version"], True

    async def _find_version(self, agent: AgentDefinition) -> str | None:
        fingerprint = _fingerprint(self._define(agent))
        params: dict[str, object] = {**API_VERSION, "limit": 100, "order": "desc"}
        while True:
            try:
                page: Any = await self._client.get(
                    self._versions_url(agent), options={"params": params}, cast_to=object
                )
            except APIStatusError as error:
                if error.status_code == 404:  # Never published.
                    return None
                raise
            for version in page["data"]:
                if (version.get("metadata") or {}).get("fingerprint") == fingerprint:
                    return version["version"]
            if not page.get("has_more"):
                return None
            params["after"] = page["last_id"]

    def _versions_url(self, agent: AgentDefinition) -> str:
        return f"{self._project}/agents/{agent.name}/versions"

    def _define(self, agent: AgentDefinition) -> dict[str, Any]:
        # OpenAI's public way to get a strict schema from a Pydantic model.
        schema = pydantic_function_tool(agent.output_type)["function"]["parameters"]
        return {
            "kind": "prompt",
            "model": self._model,
            "instructions": agent.instructions,
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": agent.output_type.__name__,
                    "schema": _drop_patterns(schema),
                    "strict": True,
                }
            },
        }


def _drop_patterns(schema: Any) -> Any:
    """Remove the text patterns Pydantic adds for amounts. OpenAI refuses their syntax."""
    if isinstance(schema, dict):
        return {
            key: _drop_patterns(value)
            for key, value in schema.items()
            if not (key == "pattern" and isinstance(value, str))
        }
    if isinstance(schema, list):
        return [_drop_patterns(item) for item in schema]
    return schema


def _fingerprint(definition: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(definition, sort_keys=True).encode()).hexdigest()


def _to_input(content: str | AgentFile) -> Any:
    if isinstance(content, str):
        return {"type": "input_text", "text": content}
    data = f"data:{content.media_type};base64,{base64.b64encode(content.content).decode()}"
    if content.media_type == "application/pdf":
        return {"type": "input_file", "filename": "document.pdf", "file_data": data}
    return {"type": "input_image", "image_url": data, "detail": "auto"}


def _read_output[Output: BaseModel](agent: AgentDefinition[Output], response: Response) -> Output:
    if response.incomplete_details and response.incomplete_details.reason == "content_filter":
        raise DocumentBlockedError
    parts = [part for item in response.output if item.type == "message" for part in item.content]
    if any(part.type == "refusal" for part in parts):
        raise DocumentRefusedError
    try:
        return agent.output_type.model_validate_json(response.output_text)
    except ValidationError as error:
        # Without the details: they would put values from the document in the log.
        logger.error("Agent %s gave no usable answer: status=%s", agent.name, response.status)
        raise ProviderError from error


def _to_app_error(error: Exception) -> AppError:
    status = code = None
    if isinstance(error, APIStatusError):
        body = error.body if isinstance(error.body, dict) else {}
        status, code = error.status_code, body.get("code")
        if code == "content_filter":
            return DocumentBlockedError()
        if code == "invalid_prompt":
            return DocumentRefusedError()
        # Azure blames the input, not our request: the file is damaged or not a real PDF or image.
        if status == 400 and body.get("param") == "input":
            return DocumentUnreadableError()

    logger.error("Foundry failed: %s status=%s code=%s", type(error).__name__, status, code)
    return ProviderError()
