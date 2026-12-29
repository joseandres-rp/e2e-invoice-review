"""Turn errors into responses, all in the same format."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.errors import AppError


class ErrorResponse(BaseModel):
    code: str
    message: str


ERROR_RESPONSES = {
    status: {"model": ErrorResponse} for status in (404, 409, 413, 415, 422, 502, 503)
}


def add_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_invalid_request)


async def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    body = ErrorResponse(code=error.code, message=error.message)
    return JSONResponse(body.model_dump(), status_code=error.status_code)


async def handle_invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
    names = [str(item["loc"][-1]).replace("_", " ") for item in error.errors()]
    message = f"Check these values: {', '.join(names)}."
    body = ErrorResponse(code="invalid_request", message=message)
    return JSONResponse(body.model_dump(), status_code=422)
