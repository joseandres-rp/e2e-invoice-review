"""A minimal chain: run async steps in order, passing the state from one to the next."""

from collections.abc import Awaitable, Callable
from typing import Protocol


class PipelineState(Protocol):
    @property
    def stopped(self) -> bool: ...


class Pipeline[State: PipelineState]:
    def __init__(self, *steps: Callable[[State], Awaitable[State]]) -> None:
        self._steps = steps

    async def run(self, state: State) -> State:
        for step in self._steps:
            if state.stopped:
                break
            state = await step(state)
        return state
