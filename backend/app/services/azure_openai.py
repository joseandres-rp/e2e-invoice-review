"""Azure OpenAI service: owns the connection that prompts and pipelines call through."""

from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIResponsesModel
from pydantic_ai.providers.azure import AzureProvider

from app.config import Settings, get_settings


class OpenAIService:
    def __init__(self, settings: Settings | None = None) -> None:
        resolved_settings = settings or get_settings()
        self.model = OpenAIResponsesModel(
            resolved_settings.azure_openai_deployment,
            provider=AzureProvider(
                azure_endpoint=resolved_settings.azure_openai_endpoint,
                api_key=resolved_settings.azure_openai_api_key,
            ),
        )

    async def create_response(self, prompt: str) -> str:
        result = await Agent(self.model).run(prompt)
        return result.output
