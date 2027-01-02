"""Keeps every test away from Azure. Pytest loads this file before the tests import the app."""

import os
import socket

import pytest

# These win over a local `.env`, so a test can never use the real addresses.
os.environ.update(
    AZURE_SQL_SERVER="example.invalid",
    AZURE_SQL_DATABASE="example",
    AZURE_STORAGE_ENDPOINT="https://example.invalid",
    AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT="https://example.invalid",
    FOUNDRY_PROJECT_ENDPOINT="https://example.invalid/api/projects/example",
    AZURE_OPENAI_DEPLOYMENT="example-model",
)


@pytest.fixture(autouse=True)
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(host: object, *args: object, **kwargs: object) -> None:
        raise AssertionError(f"A test tried to reach {host!r}. Use a fake instead.")

    monkeypatch.setattr(socket, "getaddrinfo", refuse)
