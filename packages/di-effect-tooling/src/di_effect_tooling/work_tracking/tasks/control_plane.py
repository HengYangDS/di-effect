"""Local control-plane task adapter implementation.

Responsibility: Bridge the provider-agnostic task-adapter port onto local control-plane commands.
Usage: Import from `di_effect_tooling.work_tracking.tasks.routing`.
Boundary: Deferred imports into `di_effect_cli` only; no external-provider logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Dict
from typing import cast

from di_effect_tooling.work_tracking.tasks.model import TaskState

# ============================================================================
# Types and Constants
# ============================================================================

_CONTROL_PLANE_EVENTS_MODULE = 'di_effect_cli.control_plane.state.storage.events'
_CONTROL_PLANE_TASK_STATE_MODULE = 'di_effect_cli.control_plane.state.storage.tasks'
_CONTROL_PLANE_TASK_COMMANDS_MODULE = 'di_effect_cli.control_plane.commands.tasking.tasks'

# ============================================================================
# Public API
# ============================================================================


def load_control_plane_state() -> TaskState:
    """Load local control-plane task state from events."""
    load_events_fn = cast(
        Callable[[], object],
        _resolve_callable(
            module_path=_CONTROL_PLANE_EVENTS_MODULE,
            callable_name='load_events',
        ),
    )
    build_state_fn = cast(
        Callable[[object], TaskState],
        _resolve_callable(
            module_path=_CONTROL_PLANE_TASK_STATE_MODULE,
            callable_name='build_state',
        ),
    )
    rows, notes = build_state_fn(load_events_fn())
    normalized_rows: Dict[str, Dict] = rows if isinstance(rows, dict) else {}
    metadata: Dict[str, object] = {'notes': list(notes) if isinstance(notes, list) else []}
    return normalized_rows, metadata


def run_task_add(payload: object) -> int:
    """Run local control-plane task add command."""
    return _resolve_task_command('run_task_add')(payload)


def run_task_update(payload: object) -> int:
    """Run local control-plane task update command."""
    return _resolve_task_command('run_task_update')(payload)


def run_task_move(payload: object) -> int:
    """Run local control-plane task transition command."""
    return _resolve_task_command('run_move')(payload)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_task_command(callable_name: str) -> Callable[[object], int]:
    return cast(
        Callable[[object], int],
        _resolve_callable(
            module_path=_CONTROL_PLANE_TASK_COMMANDS_MODULE,
            callable_name=callable_name,
        ),
    )


def _resolve_callable(*, module_path: str, callable_name: str) -> Callable[..., object]:
    from importlib import import_module

    module = import_module(module_path)
    candidate = getattr(module, callable_name, None)
    if not callable(candidate):
        message = (
            f'Resolved adapter attribute is not callable: module={module_path} name={callable_name}'
        )
        raise TypeError(message)
    return cast(Callable[..., object], candidate)
