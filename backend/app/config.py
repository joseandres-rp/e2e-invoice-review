from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent

# Fixed application configuration: the same everywhere, so not in the environment.
MAX_UPLOAD_BYTES = 4 * 1024 * 1024
FRONTEND_ORIGIN = "http://localhost:5173"
# Northstar policy.
NORTHSTAR_VAT_ID = "NL00449544B01"
MIN_CONFIDENCE = 0.80

DOCUMENTS_DIR = BACKEND_DIR / "data" / "documents"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    azure_document_intelligence_endpoint: str
    azure_document_intelligence_key: str

    azure_openai_endpoint: str
    azure_openai_deployment: str
    azure_openai_api_key: str

    azure_sql_server: str
    azure_sql_database: str


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
