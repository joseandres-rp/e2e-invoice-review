"""Azure OpenAI service: owns the connection and makes the calls for prompts and pipelines."""

import asyncio
import logging
from collections.abc import Sequence

from azure.core.exceptions import ClientAuthenticationError
from azure.identity import get_bearer_token_provider
from openai import AsyncOpenAI
from pydantic_ai import Agent
from pydantic_ai.exceptions import AgentRunError, ContentFilterError, ModelHTTPError
from pydantic_ai.messages import UserContent
from pydantic_ai.models.openai import OpenAIResponsesModel
from pydantic_ai.providers.azure import AzureProvider

from app.config import Settings, get_settings
from app.errors import AppError, DocumentBlockedError, DocumentUnreadableError, ProviderError
from app.services.azure_credential import get_credential

TOKEN_SCOPE = "https://cognitiveservices.azure.com/.default"

logger = logging.getLogger(__name__)


class OpenAIService:
    def __init__(self, settings: Settings | None = None) -> None:
        resolved_settings = settings or get_settings()
        get_token = get_bearer_token_provider(get_credential(), TOKEN_SCOPE)

        async def get_token_in_thread() -> str:
            # Signing in blocks. The token is kept and only renewed shortly before it expires.
            return await asyncio.to_thread(get_token)

        # The v1 address needs the plain client: `AsyncAzureOpenAI` adds a version it refuses.
        client = AsyncOpenAI(
            base_url=resolved_settings.azure_openai_endpoint, api_key=get_token_in_thread
        )
        self.model = OpenAIResponsesModel(
            resolved_settings.azure_openai_deployment, provider=AzureProvider(openai_client=client)
        )

    async def run[Output](
        self, agent: Agent[None, Output], content: str | Sequence[UserContent]
    ) -> Output:
        try:
            result = await agent.run(content, model=self.model)
        except AgentRunError as error:
            raise _to_app_error(error) from error
        except ClientAuthenticationError as error:
            logger.error("Azure sign-in failed: %s", type(error).__name__)
            raise ProviderError from error
        return result.output

    async def create_response(self, prompt: str) -> str:
        return await self.run(Agent(), prompt)


def _to_app_error(error: AgentRunError) -> AppError:
    if isinstance(error, ContentFilterError):
        return DocumentBlockedError()

    status = code = None
    if isinstance(error, ModelHTTPError):
        body = error.body if isinstance(error.body, dict) else {}
        status, code = error.status_code, body.get("code")
        if code == "content_filter":
            return DocumentBlockedError()
        # Azure blames the input, not our request: the file is damaged or not a real PDF or image.
        if status == 400 and body.get("param") == "input":
            return DocumentUnreadableError()

    logger.error("Azure OpenAI failed: %s status=%s code=%s", type(error).__name__, status, code)
    return ProviderError()
