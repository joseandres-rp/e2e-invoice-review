"""Create the database table if it does not exist. Run from `backend/`:

uv run --locked --no-sync python -m scripts.create_tables
"""

from pathlib import Path

from app.services.azure_sql import AzureSqlService

SCHEMA_PATH = Path(__file__).resolve().parent.parent / "app" / "invoices" / "schema.sql"


def main() -> None:
    print("Connecting. This can take a minute if the database is asleep.")
    with AzureSqlService().connect() as connection:
        connection.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
    print("The documents table is ready.")


if __name__ == "__main__":
    main()
