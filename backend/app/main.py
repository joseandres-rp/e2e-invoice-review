"""The FastAPI application: wiring, CORS, and error responses."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.accounting.routes import router as accounting_router
from app.config import FRONTEND_ORIGIN
from app.errors import AppError
from app.invoices.routes import router as documents_router
from app.invoices.service import DocumentService
from app.services.azure_document_intelligence import DocumentIntelligenceService
from app.services.azure_openai import OpenAIService
from app.services.azure_sql import AzureSqlService


class ErrorResponse(BaseModel):
    code: str
    message: str


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Created once and shared, so a missing setting stops the app at startup.
    app.state.documents = DocumentService(
        AzureSqlService(), OpenAIService(), DocumentIntelligenceService()
    )
    yield


app = FastAPI(
    title="Invoice Review API",
    lifespan=lifespan,
    responses={status: {"model": ErrorResponse} for status in (404, 409, 413, 415, 422, 502, 503)},
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[FRONTEND_ORIGIN],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
)
app.include_router(documents_router)
app.include_router(accounting_router)


@app.exception_handler(AppError)
async def handle_app_error(request: Request, error: AppError) -> JSONResponse:
    body = ErrorResponse(code=error.code, message=error.message)
    return JSONResponse(body.model_dump(), status_code=error.status_code)


@app.exception_handler(RequestValidationError)
async def handle_invalid_request(request: Request, error: RequestValidationError) -> JSONResponse:
    names = [str(item["loc"][-1]).replace("_", " ") for item in error.errors()]
    message = f"Check these values: {', '.join(names)}."
    body = ErrorResponse(code="invalid_request", message=message)
    return JSONResponse(body.model_dump(), status_code=422)


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
