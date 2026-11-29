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

from attrs import frozen

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.result.safe import captured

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
        name = normalize_non_empty_str(self.name, field="name")
        object.__setattr__(self, "name", name)
        if not callable(self.action):
            raise TypeError("action must be callable")
        if self.compensate is not None and not callable(self.compensate):
            raise TypeError("compensate must be callable")


@frozen
class SagaOutcome:
    """Outcome of a saga execution."""

    completed: tuple[str, ...]
    compensated: tuple[str, ...]
    result: object = None
    error: Exception | None = None


def run_saga(steps: Iterable[SagaStep], *, initial: object = None) -> SagaOutcome:
    """Execute saga steps, compensating the completed ones when a step raises.

    Every exception compensates. One that safe capture takes becomes the outcome's error; any
    other, a framework error or a cancellation, is raised again after the compensation.
    """
    completed: list[SagaStep] = []
    state = initial

    for step in steps:
        try:
            state = step.action(state)
        except BaseException as exc:
            compensated = _compensate(completed, state)
            if not captured(exc):
                raise
            return SagaOutcome(
                completed=tuple(step.name for step in completed),
                compensated=compensated,
                result=state,
                error=exc,
            )
        completed.append(step)

    return SagaOutcome(
        completed=tuple(step.name for step in completed),
        compensated=(),
        result=state,
        error=None,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _compensate(completed: list[SagaStep], state: object) -> tuple[str, ...]:
    """Run the compensations of the completed steps in reverse order; return their names.

    A compensation that raises what safe capture takes still counts as run; any other exception
    propagates.
    """
    compensated: list[str] = []
    for step in reversed(completed):
        if step.compensate is None:
            continue
        try:
            step.compensate(state)
        except Exception as exc:
            if not captured(exc):
                raise
        compensated.append(step.name)
    return tuple(compensated)
