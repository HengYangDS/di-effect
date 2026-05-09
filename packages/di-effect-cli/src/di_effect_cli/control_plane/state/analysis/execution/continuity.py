"""Task continuity helpers for control-plane read surfaces.

Responsibility: Resolve one task continuity capsule from task state, execution registry, and handoff JSON projections.
Usage: Import from board/status/diagnostic views that need continuity reads.
Boundary: Read-only continuity resolution; no mutation of state or registry.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Any
from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.io.paths import handoff_json_path
from di_effect_cli.control_plane.io.paths import path_ref
from di_effect_compat.runtime.attrs import frozen
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_handoff_json_ref_fields,
)
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_contracts.repo.transitions.capsule.queries import transition_capsule_has_handoff
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.repo.control_plane.checkout import canonical_checkout_metadata

# ============================================================================
# Public API
# ============================================================================


@frozen
class TaskContinuitySnapshot:
    """Resolved continuity projection for one task read surface."""

    transition_capsule: Dict[str, object]
    handoff_json_ref: str = ''


def resolve_task_continuity_snapshot(
    task: Dict[str, Any],
    *,
    root: Path,
    handoffs_dir: Optional[Path] = None,
    execution: Optional[Dict[str, Any]] = None,
) -> TaskContinuitySnapshot:
    """Return the resolved continuity projection for one task."""
    resolved_execution = _resolved_task_execution(execution=execution)
    transition_capsule = _resolved_task_transition_capsule(
        task,
        root=root,
        handoffs_dir=handoffs_dir,
        execution=resolved_execution,
    )
    return TaskContinuitySnapshot(
        transition_capsule=transition_capsule,
        handoff_json_ref=_resolve_task_handoff_json_ref(
            task,
            resolved_execution,
            root=root,
            handoffs_dir=handoffs_dir,
            transition_capsule=transition_capsule,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _resolved_task_execution(*, execution: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return execution or {}


def _resolved_task_transition_capsule(
    task: Dict[str, Any],
    *,
    root: Path,
    handoffs_dir: Optional[Path],
    execution: Dict[str, Any],
) -> Dict[str, object]:
    """Return the resolved task continuity capsule."""
    if isinstance(task.get('transition_capsule'), dict) and task.get('transition_capsule'):
        return resolve_transition_capsule_snapshot(task)
    if isinstance(execution.get('transition_capsule'), dict) and execution.get(
        'transition_capsule'
    ):
        return resolve_transition_capsule_snapshot(execution)
    handoff_json_ref = _resolve_task_handoff_json_ref(
        task,
        execution,
        root=root,
        handoffs_dir=handoffs_dir,
    )
    if not handoff_json_ref:
        return resolve_transition_capsule_snapshot(
            _synthesized_task_transition_capsule(task, execution)
        )
    return _load_task_transition_capsule_payload(
        task,
        execution,
        root=root,
        handoff_json_ref=handoff_json_ref,
    )


def _load_task_transition_capsule_payload(
    task: Dict[str, Any],
    execution: Dict[str, Any],
    *,
    root: Path,
    handoff_json_ref: str,
) -> Dict[str, object]:
    """Return the resolved transition capsule for one handoff JSON ref."""
    path = Path(handoff_json_ref)
    if not path.is_absolute():
        path = root / path
    if not path.is_file():
        return resolve_transition_capsule_snapshot(
            _synthesized_task_transition_capsule(task, execution)
        )
    try:
        payload = load_json_mapping(path)
    except (OSError, TypeError, ValueError):
        return resolve_transition_capsule_snapshot(
            _synthesized_task_transition_capsule(task, execution)
        )
    return resolve_transition_capsule_snapshot(payload)


def _synthesized_task_transition_capsule(
    task: Dict[str, Any],
    execution: Dict[str, Any],
) -> Dict[str, object]:
    """Return one synthesized transition capsule from current task continuity state."""
    task_capsule = resolve_transition_capsule_snapshot(task)
    execution_capsule = resolve_transition_capsule_snapshot(execution)
    checkout_metadata = canonical_checkout_metadata({**execution, **execution_capsule})
    return {
        'task_id': task.get('id')
        or execution.get('task_id')
        or task_capsule.get('subject_id')
        or execution_capsule.get('subject_id')
        or '',
        'status': task.get('status')
        or task_capsule.get('status')
        or execution_capsule.get('status')
        or '',
        'task_branch': task.get('task_branch')
        or task_capsule.get('task_branch')
        or execution_capsule.get('task_branch')
        or '',
        'updated': task_capsule.get('updated') or execution_capsule.get('updated') or '',
        'next_action': task_capsule.get('next_action')
        or execution_capsule.get('next_action')
        or '',
        'agent_id': execution_capsule.get('actor_id') or execution.get('agent_id') or '',
        'execution_id': execution_capsule.get('execution_id')
        or execution.get('execution_id')
        or '',
        'execution_disposition': execution_capsule.get('execution_disposition')
        or execution.get('disposition')
        or '',
        'checkout_root': checkout_metadata['checkout_root'],
        'checkout_branch': checkout_metadata['checkout_branch'],
        'checkout_kind': checkout_metadata['checkout_kind'],
        'primary_root': checkout_metadata['primary_root'],
        'primary_expected_branch': checkout_metadata['primary_expected_branch'],
        'expected_checkout_root': checkout_metadata.get('expected_checkout_root', ''),
    }


def _resolve_task_handoff_json_ref(
    task: Dict[str, Any],
    execution: Dict[str, Any],
    *,
    root: Path,
    handoffs_dir: Optional[Path],
    transition_capsule: Optional[Dict[str, object]] = None,
) -> str:
    """Return the canonical handoff JSON ref for one task continuity read."""
    task_id = str(task.get('id') or execution.get('task_id') or '').strip()
    return resolve_handoff_json_ref_fields(
        task,
        execution,
        derived=_derived_task_handoff_json_ref(
            task,
            execution,
            task_id=task_id,
            root=root,
            handoffs_dir=handoffs_dir,
            transition_capsule=transition_capsule,
        ),
    )


def _derived_task_handoff_json_ref(
    task: Dict[str, Any],
    execution: Dict[str, Any],
    *,
    task_id: str,
    root: Path,
    handoffs_dir: Optional[Path],
    transition_capsule: Optional[Dict[str, object]],
) -> str:
    """Return the implied handoff JSON ref when continuity semantics are present."""
    if not task_id:
        return ''
    sources: Tuple[object, ...] = (task, execution)
    if isinstance(transition_capsule, dict) and transition_capsule:
        sources = ({'transition_capsule': transition_capsule}, *sources)
    for source in sources:
        if not transition_capsule_has_handoff(source):
            continue
        return path_ref(handoff_json_path(task_id, handoffs_dir=handoffs_dir), root=root)
    return ''
