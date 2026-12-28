"""The building blocks of a pipeline: steps, their results, and the chain that runs them."""

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator, Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any, ClassVar

from pydantic_core import to_jsonable_python

from app.services.azure_document_intelligence import DocumentIntelligenceService
from app.services.azure_foundry import FoundryAgentService


class Step[Output](ABC):
    """One unit of work. Subclass it and add the class to `steps/__init__.py`."""

    name: ClassVar[str]
    # What the user sees while this step runs.
    label: ClassVar[str]
    # Steps whose results this one reads. They must come earlier in the pipeline.
    requires: ClassVar[tuple[type["Step"], ...]] = ()

    @abstractmethod
    async def run(self, context: "PipelineContext") -> Output: ...

    def should_stop(self, output: Output) -> bool:
        """Return True to skip all remaining steps."""
        return False


class StepResults:
    """The output of every step that ran, in order."""

    def __init__(self) -> None:
        self._outputs: dict[type[Step], Any] = {}

    def add[Output](self, step: type[Step[Output]], output: Output) -> None:
        self._outputs[step] = output

    def get[Output](self, step: type[Step[Output]]) -> Output:
        if step not in self._outputs:
            raise LookupError(f"Step '{step.name}' has no result: it did not run.")
        return self._outputs[step]

    def find[Output](self, step: type[Step[Output]]) -> Output | None:
        return self._outputs.get(step)

    def __iter__(self) -> Iterator[tuple[type[Step], Any]]:
        return iter(self._outputs.items())

    def to_json(self) -> dict[str, Any]:
        return {step.name: to_jsonable_python(output) for step, output in self}


@dataclass(frozen=True)
class PipelineContext:
    """What every step can use: the file, the services, and earlier results."""

    content: bytes
    media_type: str
    agents: FoundryAgentService
    document_intelligence: DocumentIntelligenceService
    results: StepResults = field(default_factory=StepResults)

    def get[Output](self, step: type[Step[Output]]) -> Output:
        return self.results.get(step)


class Pipeline:
    def __init__(self, steps: Sequence[type[Step]]) -> None:
        _check_steps(steps)
        self.steps = tuple(steps)

    async def run(self, context: PipelineContext) -> StepResults:
        async for _ in self.stream(context):
            pass
        return context.results

    async def stream(self, context: PipelineContext) -> AsyncIterator[type[Step]]:
        """Run the steps, yielding each one just before it starts."""
        for step_class in self.steps:
            yield step_class
            step = step_class()
            output = await step.run(context)
            context.results.add(step_class, output)
            if step.should_stop(output):
                break


def _check_steps(steps: Sequence[type[Step]]) -> None:
    """Fail at startup, before any paid call, when the list of steps cannot work."""
    earlier: set[type[Step]] = set()
    names: set[str] = set()
    for step in steps:
        if step.name in names:
            raise ValueError(f"Two steps are named '{step.name}'.")
        missing = [required.name for required in step.requires if required not in earlier]
        if missing:
            raise ValueError(f"Step '{step.name}' needs these steps before it: {missing}.")
        earlier.add(step)
        names.add(step.name)
