"""The one Azure sign-in every service shares, so no key is stored anywhere."""

from functools import lru_cache

from azure.identity import DefaultAzureCredential


@lru_cache
def get_credential() -> DefaultAzureCredential:
    """Sign in as whoever ran `az login`, or as the app's managed identity in Azure."""
    return DefaultAzureCredential()
