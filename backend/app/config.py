from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent

# Fixed application configuration: the same everywhere, so not in the environment.
MAX_UPLOAD_BYTES = 4 * 1024 * 1024
DOCUMENTS_CONTAINER = "documents"
# Northstar policy.
NORTHSTAR_VAT_ID = "NL00449544B01"
MIN_CONFIDENCE = 0.80

# The built screens. They exist in the container image, and locally after `pnpm build`.
FRONTEND_DIST = BACKEND_DIR.parent / "frontend" / "dist"


class AgentSettings(BaseSettings):
    """What is needed to publish and call the Foundry agents."""

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        # A missing setting must not print the others, which could include secrets.
        hide_input_in_errors=True,
    )

    foundry_project_endpoint: str
    # The model the agents run on.
    azure_openai_deployment: str


class Settings(AgentSettings):
    azure_document_intelligence_endpoint: str

    azure_sql_server: str
    azure_sql_database: str

    azure_storage_endpoint: str

    # Only for local development, where Vite serves the screens from another address.
    frontend_origin: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
