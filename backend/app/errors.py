"""Errors the API can explain to a client. Messages never contain provider details."""


class AppError(Exception):
    status_code = 500
    code = "internal_error"
    message = "Something went wrong."


class FileTooLargeError(AppError):
    status_code = 413
    code = "file_too_large"
    message = "The file is larger than 4 MB."


class UnsupportedFileTypeError(AppError):
    status_code = 415
    code = "unsupported_file_type"
    message = "Upload a PDF, PNG, or JPEG file."


class EmptyFileError(AppError):
    status_code = 422
    code = "invalid_request"
    message = "The file is empty."


class DocumentBlockedError(AppError):
    status_code = 422
    code = "document_blocked"
    message = "The document was blocked by a safety filter. Review it by hand."


class DocumentRefusedError(AppError):
    status_code = 422
    code = "document_refused"
    message = "The AI model refused this document. Try again, or review it by hand."


class DocumentUnreadableError(AppError):
    status_code = 422
    code = "document_unreadable"
    message = "The document could not be read. It may be damaged."


class ProviderError(AppError):
    status_code = 502
    code = "provider_error"
    message = "The document service is unavailable. Try again later."


class AgentNotPublishedError(AppError):
    status_code = 503
    code = "agent_not_published"
    message = "The AI agent for this version of the app isn't published yet."


class DocumentNotFoundError(AppError):
    status_code = 404
    code = "document_not_found"
    message = "This document is no longer in the history."


class DatabaseUnavailableError(AppError):
    status_code = 503
    code = "database_unavailable"
    message = "The database is unavailable. Try again in a minute."


class StorageUnavailableError(AppError):
    status_code = 503
    code = "storage_unavailable"
    message = "The file storage is unavailable. Try again in a minute."


class NotReviewableError(AppError):
    status_code = 409
    code = "not_reviewable"
    message = "Only invoices and receipts can be reviewed."


class ApprovalBlockedError(AppError):
    status_code = 409
    code = "approval_blocked"
    message = "This document still has errors. Correct them before approving it."


class NothingToCorrectError(AppError):
    status_code = 409
    code = "nothing_to_correct"
    message = "There is nothing to ask the supplier about this document."


class StatusChangedError(AppError):
    status_code = 409
    code = "status_changed"
    message = "This document was approved, rejected, or reopened elsewhere. Open it again."
