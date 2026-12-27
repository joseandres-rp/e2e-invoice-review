"""Azure SQL service: opens connections and hides driver errors."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager

import mssql_python
from azure.identity import DefaultAzureCredential
from mssql_python import Connection, RetryPolicy

from app.config import Settings, get_settings
from app.errors import DatabaseUnavailableError

logger = logging.getLogger(__name__)

# The database only sleeps when nothing is connected. Pooled connections stay open, which would keep
# it awake and use up the free allowance.
mssql_python.pooling(enabled=False)

# The database sleeps when idle and takes up to a minute to wake. Meanwhile it refuses connections.
WAKE_UP_RETRY = RetryPolicy(max_attempts=10, backoff="fixed", base_delay=8, jitter=False)
LOGIN_TIMEOUT_SECONDS = 15


class AzureSqlService:
    def __init__(self, settings: Settings | None = None) -> None:
        resolved_settings = settings or get_settings()
        self._connection_string = (
            f"Server={resolved_settings.azure_sql_server};"
            f"Database={resolved_settings.azure_sql_database};Encrypt=yes;"
        )
        # Signs in as whoever ran `az login`, so there is no password.
        self._credential = DefaultAzureCredential()

    @contextmanager
    def connect(self) -> Iterator[Connection]:
        """Open a connection. It commits at the end, or rolls back after an error."""
        try:
            with mssql_python.connect(
                self._connection_string,
                token_provider=self._credential,
                timeout=LOGIN_TIMEOUT_SECONDS,
                retry_policy=WAKE_UP_RETRY,
            ) as connection:
                yield connection
        except mssql_python.Error as error:
            logger.error("Azure SQL failed: %s", error)
            raise DatabaseUnavailableError from error

    def check(self) -> None:
        """Wake the database, or fail if it can't be reached."""
        with self.connect() as connection:
            connection.execute("SELECT 1")
