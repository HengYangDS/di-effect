"""Saga orchestration helpers.

Responsibility: Define saga steps and compensation coordination.
Usage: Use to orchestrate multi-step transactions.
Boundary: No persistence or message transport.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from collections.abc import Iterable

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class SagaStep:
    """A single saga step with optional compensation."""

    name: str
    action: Callable[[object], object]
    compensate: Callable[[object], object] | None = None

    def __attrs_post_init__(self) -> None:
        """Normalize fields and validate callables."""
        name = normalize_non_empty_str(self.name, field='name')
        object.__setattr__(self, 'name', name)
        if not callable(self.action):
            raise TypeError('action must be callable')
        if self.compensate is not None and not callable(self.compensate):
            raise TypeError('compensate must be callable')


@frozen
class SagaOutcome:
    """Outcome of a saga execution."""

    completed: tuple[str, ...]
    compensated: tuple[str, ...]
    result: object = None
    error: Exception | None = None


def run_saga(steps: Iterable[SagaStep], *, initial: object = None) -> SagaOutcome:
    """Execute saga steps with compensation on failure."""
    completed: list[SagaStep] = []
    compensated: list[str] = []
    state = initial
    error: Exception | None = None

    for step in steps:
        try:
            state = step.action(state)
        except DEFAULT_SAFE_EXCEPTIONS as exc:
            error = exc
            break
        completed.append(step)

    if error is not None:
        for step in reversed(completed):
            if step.compensate is None:
                continue
            try:
                step.compensate(state)
                compensated.append(step.name)
            except DEFAULT_SAFE_EXCEPTIONS:
                compensated.append(step.name)
        return SagaOutcome(
            completed=tuple(step.name for step in completed),
            compensated=tuple(compensated),
            result=state,
            error=error,
        )

    return SagaOutcome(
        completed=tuple(step.name for step in completed),
        compensated=tuple(compensated),
        result=state,
        error=None,
    )
