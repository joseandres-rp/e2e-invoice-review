from datetime import UTC, datetime

import pytest

from app.documents import cleanup
from app.errors import DatabaseUnavailableError

MIDNIGHT = datetime(2026, 7, 20, tzinfo=UTC)


class FakeAzure:
    """Plays both the storage and the database, and remembers the order of the calls."""

    def __init__(self, names: list[str], database_works: bool = True) -> None:
        self.names, self.database_works = names, database_works
        self.calls: list[object] = []

    def list_before(self, moment: datetime) -> list[str]:
        assert moment == MIDNIGHT
        return self.names

    def delete_before(self, moment: datetime) -> int:
        assert moment == MIDNIGHT
        self.calls.append("database")
        if not self.database_works:
            raise DatabaseUnavailableError
        return len(self.names)

    def delete_files(self, names: list[str]) -> None:
        self.calls.append(names)


@pytest.fixture
def use(monkeypatch):
    def replace(azure: FakeAzure) -> None:
        for name in ("BlobStorageService", "AzureSqlService"):
            monkeypatch.setattr(cleanup, name, lambda: None)
        for name in ("DocumentStorage", "DocumentRepository"):
            monkeypatch.setattr(cleanup, name, lambda _: azure)

    return replace


def test_database_stays_asleep_when_there_are_no_files(use):
    azure = FakeAzure([])
    use(azure)

    cleanup.delete_before(MIDNIGHT)

    assert azure.calls == []


def test_files_are_deleted_last(use):
    azure = FakeAzure(["a.pdf", "b.png"])
    use(azure)

    cleanup.delete_before(MIDNIGHT)

    assert azure.calls == ["database", ["a.pdf", "b.png"]]


def test_files_are_kept_when_the_database_fails(use):
    azure = FakeAzure(["a.pdf"], database_works=False)
    use(azure)

    with pytest.raises(DatabaseUnavailableError):
        cleanup.delete_before(MIDNIGHT)

    assert azure.calls == ["database"]
