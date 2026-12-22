"""Azure OpenAI service.

Callers get plain text; OpenAI SDK types stay in this file.
"""

from openai import OpenAI

from app.config import Settings, get_settings


class OpenAIService:
    def __init__(self, settings: Settings | None = None) -> None:
        resolved_settings = settings or get_settings()
        self._deployment = resolved_settings.azure_openai_deployment
        self._client = OpenAI(
            base_url=resolved_settings.azure_openai_endpoint,
            api_key=resolved_settings.azure_openai_api_key,
        )

    def generate_text(self, prompt: str) -> str:
        response = self._client.responses.create(model=self._deployment, input=prompt)
        if not response.output_text:
            raise ValueError(f"{self._deployment} returned no text (status: {response.status})")
        return response.output_text
