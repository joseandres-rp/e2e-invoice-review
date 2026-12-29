"""The FastAPI application: wiring and the built screens. The endpoints are in `api/`."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from app.api.errors import ERROR_RESPONSES, add_error_handlers
from app.api.router import api_router
from app.config import FRONTEND_DIST, get_settings
from app.documents.service import DocumentService
from app.services.azure_blob import BlobStorageService
from app.services.azure_document_intelligence import DocumentIntelligenceService
from app.services.azure_foundry import FoundryAgentService
from app.services.azure_sql import AzureSqlService


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Created once and shared, so a missing setting stops the app at startup.
    app.state.documents = DocumentService(
        AzureSqlService(),
        BlobStorageService(),
        FoundryAgentService(),
        DocumentIntelligenceService(),
    )
    yield


app = FastAPI(
    title="Invoice Review API",
    lifespan=lifespan,
    responses=ERROR_RESPONSES,
)
if frontend_origin := get_settings().frontend_origin:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[frontend_origin],
        allow_methods=["GET", "POST", "PUT", "DELETE"],
    )
add_error_handlers(app)
app.include_router(api_router)


class Screens(StaticFiles):
    def file_response(self, *args: Any, **kwargs: Any) -> Response:
        response = super().file_response(*args, **kwargs)
        # Browsers ask again each time, so a new release never mixes with an older one.
        response.headers["Cache-Control"] = "no-cache"
        return response


# Last, so it only gets the addresses that no endpoint has.
if FRONTEND_DIST.is_dir():
    app.mount("/", Screens(directory=FRONTEND_DIST, html=True), name="screens")
