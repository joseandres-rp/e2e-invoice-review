import asyncio

import pytest

from app.accounting.catalog import LedgerAccount
from app.documents.database.records import DocumentRecord, ReviewStatus
from app.documents.events import DoneEvent, StepEvent, StepsEvent
from app.documents.review.corrections import read_fields
from app.documents.review.fields import ReviewInput
from app.documents.service import DocumentService
from app.errors import (
    ApprovalBlockedError,
    DatabaseUnavailableError,
    NothingToCorrectError,
    NotReviewableError,
    StatusChangedError,
    StorageUnavailableError,
)
from app.schemas.common import Language
from tests.examples import DOCUMENT_ID, make_invoice, make_record
from tests.test_pipeline import FakeAzure

WITH_ERROR = make_invoice(document_number=None)


class FakeDatabase:
    """Keeps one document, like the repository does."""

    def __init__(self, record: DocumentRecord | None = None) -> None:
        self.record = record
        self.fails_on_add = False
        self.decided_elsewhere = False
        self.failed_checks: int | None = None

    def check(self) -> None:
        pass

    def add(self, processed, extension, failed_checks) -> None:
        if self.fails_on_add:
            raise DatabaseUnavailableError
        self.record = DocumentRecord(processed=processed)
        self.failed_checks = failed_checks

    def get(self, document_id) -> DocumentRecord:
        return self.record

    def get_extension(self, document_id) -> str:
        return ".pdf"

    def save_review(self, document_id, corrections, ledger_account, document, failed_checks):
        self.failed_checks = failed_checks
        return self._update(corrections=corrections, ledger_account=ledger_account)

    def decide(self, document_id, status, ledger_account, reason):
        return self._update(status=status, ledger_account=ledger_account, rejection_reason=reason)

    def delete(self, document_id) -> None:
        self.record = None

    def _update(self, **changes) -> bool:
        if self.decided_elsewhere:
            return False
        self.record = self.record.model_copy(update=changes)
        return True


class FakeStorage:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.works = True

    def check(self) -> None:
        if not self.works:
            raise StorageUnavailableError

    def save(self, name, content, media_type) -> None:
        self.files[name] = content

    def delete(self, name) -> None:
        if not self.works:
            raise StorageUnavailableError
        self.files.pop(name, None)


class Setup:
    def __init__(self, document=None, **record: object) -> None:
        self.database = FakeDatabase(make_record(document, **record) if document else None)
        self.storage = FakeStorage()
        self.azure = FakeAzure("invoice")
        self.service = DocumentService(self.database, self.storage, self.azure, self.azure)
        self.service._repository = self.database

    def process(self) -> list:
        async def collect() -> list:
            return [event async for event in self.service.process("a.pdf", b"file", ".pdf")]

        return asyncio.run(collect())


def test_processing_reports_every_step_and_saves():
    setup = Setup()

    steps, *started, done = setup.process()

    assert isinstance(steps, StepsEvent)
    assert all(isinstance(event, StepEvent) for event in started)
    assert [event.name for event in started] == [step.name for step in steps.steps]
    assert isinstance(done, DoneEvent)
    assert setup.storage.files == {f"{done.document.id}.pdf": b"file"}
    blocking = [check for check in done.document.checks if check.blocks_approval]
    assert setup.database.failed_checks == len(blocking) > 0


def test_nothing_is_paid_when_the_storage_is_down():
    setup = Setup()
    setup.storage.works = False

    with pytest.raises(StorageUnavailableError):
        setup.process()

    assert setup.azure.calls == []


def test_failed_save_leaves_no_file_behind():
    setup = Setup()
    setup.database.fails_on_add = True

    with pytest.raises(DatabaseUnavailableError):
        setup.process()

    assert setup.storage.files == {}


def test_correct_invoice_is_approved():
    response = Setup(make_invoice()).service.approve(DOCUMENT_ID)

    assert response.status == ReviewStatus.APPROVED


def test_invoice_with_an_error_is_not_approved():
    setup = Setup(WITH_ERROR)

    with pytest.raises(ApprovalBlockedError):
        setup.service.approve(DOCUMENT_ID)

    assert setup.database.record.status == ReviewStatus.PENDING


def test_invoice_with_an_error_can_be_rejected():
    response = Setup(WITH_ERROR).service.reject(DOCUMENT_ID, "Wrong")

    assert response.status == ReviewStatus.REJECTED
    assert response.rejection_reason == "Wrong"


def test_decision_made_elsewhere_is_reported():
    setup = Setup(make_invoice())
    setup.database.decided_elsewhere = True

    with pytest.raises(StatusChangedError):
        setup.service.approve(DOCUMENT_ID)


def test_other_document_cannot_be_reviewed():
    setup = Setup()
    setup.database.record = make_record(None)

    with pytest.raises(NotReviewableError):
        setup.service.approve(DOCUMENT_ID)
    with pytest.raises(NotReviewableError):
        setup.service.reject(DOCUMENT_ID, "Wrong")
    with pytest.raises(NotReviewableError):
        setup.service.save_review(DOCUMENT_ID, ReviewInput(), LedgerAccount.OTHER)


def test_saving_unchanged_values_stores_no_corrections():
    setup = Setup(make_invoice())
    fields = ReviewInput(**read_fields(make_invoice()).model_dump())

    setup.service.save_review(DOCUMENT_ID, fields, LedgerAccount.FUEL)

    assert setup.database.record.corrections is None
    assert setup.database.record.ledger_account == LedgerAccount.FUEL


def test_correction_removes_the_error():
    setup = Setup(WITH_ERROR)
    fields = ReviewInput(**read_fields(WITH_ERROR).model_dump() | {"document_number": "DE-1"})

    response = setup.service.save_review(DOCUMENT_ID, fields, LedgerAccount.MAINTENANCE)

    assert setup.database.failed_checks == 0
    assert response.can_approve


def test_email_needs_a_problem_the_supplier_can_fix():
    setup = Setup(make_invoice())

    with pytest.raises(NothingToCorrectError):
        asyncio.run(setup.service.draft_correction_email(DOCUMENT_ID, Language.DUTCH))

    assert setup.azure.calls == []


def test_document_stays_listed_when_its_file_cannot_be_deleted():
    setup = Setup(make_invoice())
    setup.storage.works = False

    with pytest.raises(StorageUnavailableError):
        setup.service.delete(DOCUMENT_ID)

    assert setup.database.record is not None
