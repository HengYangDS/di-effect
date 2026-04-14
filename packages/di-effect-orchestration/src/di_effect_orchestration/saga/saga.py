"""Saga orchestration helpers.

Responsibility: Define saga steps and compensation coordination.
Usage: Use to orchestrate multi-step transactions.
Boundary: No persistence or message transport.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.result.safe import DEFAULT_SAFE_EXCEPTIONS

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'SagaStep',
    'SagaOutcome',
    'run_saga',
]

# ============================================================================
# Public API
# ============================================================================


@frozen
class SagaStep:
    """A single saga step with optional compensation.

    Attributes:
        name (str): Step name.
        action (Callable[[Any], Any]): Forward action for the step.
        compensate (Optional[Callable[[Any], Any]]): Optional compensation action.
    """

    name: str
    action: Callable[[Any], Any]
    compensate: Optional[Callable[[Any], Any]] = None

    def __attrs_post_init__(self) -> None:
        """Normalize fields and validate callables.

        Raises:
            TypeError: If action or compensate is not callable.
        """
        name = normalize_non_empty_str(self.name, field='name')
        object.__setattr__(self, 'name', name)
        if not callable(self.action):
            raise TypeError('action must be callable')
        if self.compensate is not None and not callable(self.compensate):
            raise TypeError('compensate must be callable')


@frozen
class SagaOutcome:
    """Outcome of a saga execution.

    Attributes:
        completed (Tuple[str, ...]): Step names completed before termination.
        compensated (Tuple[str, ...]): Step names compensated after failure.
        result (Any): Final saga state.
        error (Optional[Exception]): Error raised by the failed step, if any.
    """

    completed: Tuple[str, ...]
    compensated: Tuple[str, ...]
    result: Any = None
    error: Optional[Exception] = None


def run_saga(steps: Iterable[SagaStep], *, initial: Any = None) -> SagaOutcome:
    """Execute saga steps with compensation on failure.

    Args:
        steps (Iterable[SagaStep]): Saga steps to execute in order.
        initial (Any): Initial saga state.

    Returns:
        SagaOutcome: Saga execution outcome.
    """
    completed: List[SagaStep] = []
    compensated: List[str] = []
    state = initial
    error: Optional[Exception] = None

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
