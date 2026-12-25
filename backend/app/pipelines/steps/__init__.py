"""The steps of the document pipeline, in the order they run.

To add a step, write its class in this folder and add it to `STEPS`.
To remove a step, take it off `STEPS`.
"""

from app.pipelines.steps.classify import ClassifyStep
from app.pipelines.steps.extract import ExtractStep
from app.pipelines.steps.ledger import LedgerStep
from app.pipelines.steps.normalize import NormalizeStep
from app.pipelines.steps.validate import ValidateStep

STEPS = [
    ClassifyStep,
    ExtractStep,
    NormalizeStep,
    ValidateStep,
    LedgerStep,
]
