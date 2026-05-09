"""Task-execution replay-state model.

Responsibility: Define the replay-state projection stored beside one execution record.
Usage: Import when recording task replay or closeout outcomes.
Boundary: Model declaration only; no store access or transition logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskExecutionReplayState:
    """Stable replay-state projection stored beside one execution record."""

    status: str = ''
    conflict_paths: Tuple[str, ...] = ()
    failure_detail: str = ''


def task_execution_replay_state(
    *,
    status: object = '',
    conflict_paths: Iterable[object] = (),
    failure_detail: object = '',
) -> TaskExecutionReplayState:
    """Return one normalized replay-state projection."""
    return TaskExecutionReplayState(
        status=_text_token(status),
        conflict_paths=_conflict_paths_token(conflict_paths),
        failure_detail=_text_token(failure_detail),
    )


def normalize_task_execution_replay_state(
    replay: Optional[TaskExecutionReplayState] = None,
) -> TaskExecutionReplayState:
    """Return the normalized replay projection stored in the registry."""
    candidate = replay or TaskExecutionReplayState()
    return task_execution_replay_state(
        status=candidate.status,
        conflict_paths=candidate.conflict_paths,
        failure_detail=candidate.failure_detail,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _text_token(value: object) -> str:
    return str(value or '').strip()


def _conflict_paths_token(values: Iterable[object]) -> Tuple[str, ...]:
    if isinstance(values, (str, bytes)):
        values = (values,)
    normalized = []
    for value in values:
        token = _text_token(value)
        if token:
            normalized.append(token)
    return tuple(normalized)
