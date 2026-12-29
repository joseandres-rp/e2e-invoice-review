"""The result of one check."""

from enum import StrEnum

from app.schemas.common import Schema


class CheckStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    NOT_CHECKED = "not_checked"


class Severity(StrEnum):
    ERROR = "error"  # Blocks approval.
    WARNING = "warning"


class ValidationCheck(Schema):
    name: str
    status: CheckStatus
    message: str
    issue_code: str | None = None
    severity: Severity = Severity.ERROR

    @property
    def blocks_approval(self) -> bool:
        return self.status == CheckStatus.FAILED and self.severity == Severity.ERROR
