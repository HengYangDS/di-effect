"""Task-execution transition-context helpers.

Responsibility: resolve governed transition rows for task-execution writes.
Usage: import from task-execution and closeout runtimes that need transition passthrough.
Boundary: reads chronicle-backed task state and execution records only; no mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_contracts.repo.transitions.contract.normalization import (
    normalize_transition_contract_rows,
)
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_tooling.repo.chronicle.loading import load_transition_chronicle_rows
from di_effect_tooling.repo.chronicle.normalization import normalize_transition_chronicle_event
from di_effect_tooling.repo.chronicle.paths import CHRONICLE_JSONL_REL
from di_effect_tooling.repo.control_plane.paths import resolve_control_plane_state_root
from di_effect_tooling.repo.task_execution.store.registry import current_execution_for_task

# ============================================================================
# Public API
# ============================================================================


def load_control_plane_task_rows(
    root: Path,
    *,
    current_root: Optional[Path] = None,
) -> Dict[str, Dict[str, object]]:
    """Load control-plane task state from one explicit checkout context."""
    chronicle_file = (
        resolve_control_plane_state_root(root, current_root=current_root) / CHRONICLE_JSONL_REL
    )
    events = []
    for row in load_transition_chronicle_rows(chronicle_file):
        normalized = normalize_transition_chronicle_event(row)
        if normalized is not None:
            events.append(normalized)
    build_state = _control_plane_build_state_callable()
    if build_state is None:
        return {}
    tasks, _notes = build_state(events)
    return _task_rows(tasks)


def resolve_task_execution_transition_rows(
    task_id: str,
    *,
    execution: Optional[Mapping[str, object]] = None,
    executions: Optional[Dict[str, Dict[str, object]]] = None,
    control_plane_tasks: Optional[Mapping[str, Mapping[str, object]]] = None,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
) -> List[Dict[str, object]]:
    """Resolve explicit governed transition rows for one task execution write."""
    normalized_task_id = str(task_id or '').strip()
    if not normalized_task_id:
        return []
    if execution is None and executions is not None:
        execution = current_execution_for_task(normalized_task_id, executions=executions)
    elif execution is None and root is not None:
        execution = current_execution_for_task(
            normalized_task_id,
            root=root,
            current_root=current_root,
        )
    execution_rows = (
        normalize_transition_contract_rows(execution.get('transitions'))
        if isinstance(execution, Mapping)
        else []
    )
    if execution_rows:
        return execution_rows
    task_rows = (
        _task_rows(control_plane_tasks)
        if control_plane_tasks is not None
        else (
            load_control_plane_task_rows(root, current_root=current_root)
            if root is not None
            else {}
        )
    )
    task_row = task_rows.get(normalized_task_id) or {}
    return normalize_transition_contract_rows(task_row.get('transitions'))


# ============================================================================
# Private Helpers
# ============================================================================


def _control_plane_build_state_callable() -> Optional[Callable[[object], Tuple[object, object]]]:
    try:
        module = import_module('di_effect_cli.control_plane.state.storage.tasks')
    except ImportError:
        return None
    candidate = getattr(module, 'build_state', None)
    return candidate if callable(candidate) else None


def _task_rows(rows: object) -> Dict[str, Dict[str, object]]:
    if not isinstance(rows, Mapping):
        return {}
    normalized: Dict[str, Dict[str, object]] = {}
    for key, value in rows.items():
        task_id = str(key or '').strip()
        if not task_id:
            continue
        normalized[task_id] = mapping_payload(value)
    return normalized
