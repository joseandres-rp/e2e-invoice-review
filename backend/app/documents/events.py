"""The live progress of processing. The frontend gets one of these per line."""

from typing import Literal

from pydantic import BaseModel

from app.documents.response import DocumentResponse


class StepInfo(BaseModel):
    name: str
    label: str


class StepsEvent(BaseModel):
    """Sent first: every step that may run, in order."""

    event: Literal["steps"] = "steps"
    steps: list[StepInfo]


class StepEvent(BaseModel):
    """Sent when a step starts."""

    event: Literal["step"] = "step"
    name: str


class DoneEvent(BaseModel):
    event: Literal["done"] = "done"
    document: DocumentResponse


class ErrorEvent(BaseModel):
    event: Literal["error"] = "error"
    code: str
    message: str


type ProcessingEvent = StepsEvent | StepEvent | DoneEvent | ErrorEvent
