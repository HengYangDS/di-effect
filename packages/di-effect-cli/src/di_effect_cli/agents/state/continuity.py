"""Task continuity helpers for control-plane read surfaces.

Responsibility: Resolve one task continuity capsule from task state,
execution registry, and handoff JSON projections.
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
<<<<<<< HEAD

from di_effect_cli.agents.io.paths import handoff_json_path
from di_effect_cli.agents.io.paths import path_ref
from di_effect_cli.agents.state.executions import current_execution_for_task
from di_effect_contracts.repo.transition_capsule import resolve_handoff_json_ref_fields
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot
from di_effect_contracts.repo.transition_capsule import transition_capsule_has_handoff
from di_effect_stdlib.config.loaders.files import load_json_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_task_transition_capsule',
    'resolve_task_handoff_json_ref',
]

# ============================================================================
# Public API
# ============================================================================


def load_task_transition_capsule(
    task: Dict[str, Any],
    *,
    root: Path,
    handoffs_dir: Optional[Path] = None,
    execution: Optional[Dict[str, Any]] = None,
) -> Dict[str, object]:
    """Return one resolved task continuity capsule."""
    if isinstance(task.get('transition_capsule'), dict) and task.get('transition_capsule'):
        return resolve_transition_capsule_snapshot(task)
    resolved_execution = (
        execution
        if execution is not None
        else current_execution_for_task(str(task.get('id') or '').strip()) or {}
    )
    if (
        isinstance(resolved_execution.get('transition_capsule'), dict)
        and resolved_execution.get('transition_capsule')
    ):
        return resolve_transition_capsule_snapshot(resolved_execution)
    handoff_json_ref = resolve_task_handoff_json_ref(
        task,
        root=root,
        handoffs_dir=handoffs_dir,
        execution=resolved_execution,
    )
    if not handoff_json_ref:
        return resolve_transition_capsule_snapshot(
            _task_transition_capsule_fallback(task, resolved_execution)
        )
    path = Path(handoff_json_ref)
    if not path.is_absolute():
        path = root / path
    if not path.is_file():
        return resolve_transition_capsule_snapshot(
            _task_transition_capsule_fallback(task, resolved_execution)
        )
    try:
        payload = load_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return resolve_transition_capsule_snapshot(
            _task_transition_capsule_fallback(task, resolved_execution)
        )
    return resolve_transition_capsule_snapshot(payload)


def resolve_task_handoff_json_ref(
    task: Dict[str, Any],
    *,
    root: Path,
    handoffs_dir: Optional[Path] = None,
    execution: Optional[Dict[str, Any]] = None,
    transition_capsule: Optional[Dict[str, object]] = None,
) -> str:
    """Return the canonical handoff JSON ref for one task continuity read."""
    resolved_execution = (
        execution
        if execution is not None
        else current_execution_for_task(str(task.get('id') or '').strip()) or {}
    )
    task_id = str(task.get('id') or resolved_execution.get('task_id') or '').strip()
    return resolve_handoff_json_ref_fields(
        task,
        resolved_execution,
        derived=_derived_task_handoff_json_ref(
            task,
            resolved_execution,
            task_id=task_id,
            root=root,
            handoffs_dir=handoffs_dir,
            transition_capsule=transition_capsule,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _task_transition_capsule_fallback(
    task: Dict[str, Any],
    execution: Dict[str, Any],
) -> Dict[str, object]:
    """Return one compatibility payload for task transition fallback reads."""
    task_capsule = resolve_transition_capsule_snapshot(task)
    execution_capsule = resolve_transition_capsule_snapshot(execution)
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
        'next_action': task_capsule.get('next_action') or execution_capsule.get('next_action') or '',
        'agent_id': execution_capsule.get('actor_id') or execution.get('agent_id') or '',
        'execution_id': execution_capsule.get('execution_id') or execution.get('execution_id') or '',
        'execution_disposition': execution_capsule.get('execution_disposition')
        or execution.get('disposition')
        or '',
        'checkout_root': execution_capsule.get('checkout_root') or execution.get('checkout_root') or '',
        'checkout_branch': execution_capsule.get('checkout_branch')
        or execution.get('checkout_branch')
        or '',
        'checkout_kind': execution_capsule.get('checkout_kind') or execution.get('checkout_kind') or '',
        'primary_root': execution_capsule.get('primary_root') or execution.get('primary_root') or '',
        'primary_expected_branch': execution_capsule.get('primary_expected_branch')
        or execution.get('primary_expected_branch')
        or '',
        'expected_checkout_root': execution_capsule.get('expected_checkout_root')
        or execution.get('expected_checkout_root')
        or '',
    }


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
    sources: tuple[object, ...] = (task, execution)
||||||| cdf0a5b61
=======
from typing import Tuple

from di_effect_contracts.repo.transition_capsule import resolve_handoff_json_ref_fields
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot
from di_effect_contracts.repo.transition_capsule import transition_capsule_has_handoff

from di_effect_cli.agents.io.paths import handoff_json_path
from di_effect_cli.agents.io.paths import path_ref
from di_effect_cli.agents.state.executions import current_execution_for_task
from di_effect_stdlib.config.loaders.files import load_json_mapping

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'load_task_transition_capsule',
    'resolve_task_handoff_json_ref',
]

# ============================================================================
# Public API
# ============================================================================


def load_task_transition_capsule(
    task: Dict[str, Any],
    *,
    root: Path,
    handoffs_dir: Optional[Path] = None,
    execution: Optional[Dict[str, Any]] = None,
) -> Dict[str, object]:
    """Return one resolved task continuity capsule."""
    if isinstance(task.get('transition_capsule'), dict) and task.get('transition_capsule'):
        return resolve_transition_capsule_snapshot(task)
    resolved_execution = (
        execution
        if execution is not None
        else current_execution_for_task(str(task.get('id') or '').strip()) or {}
    )
    if isinstance(resolved_execution.get('transition_capsule'), dict) and resolved_execution.get(
        'transition_capsule'
    ):
        return resolve_transition_capsule_snapshot(resolved_execution)
    handoff_json_ref = resolve_task_handoff_json_ref(
        task,
        root=root,
        handoffs_dir=handoffs_dir,
        execution=resolved_execution,
    )
    if not handoff_json_ref:
        return resolve_transition_capsule_snapshot(
            _task_transition_capsule_fallback(task, resolved_execution)
        )
    path = Path(handoff_json_ref)
    if not path.is_absolute():
        path = root / path
    if not path.is_file():
        return resolve_transition_capsule_snapshot(
            _task_transition_capsule_fallback(task, resolved_execution)
        )
    try:
        payload = load_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return resolve_transition_capsule_snapshot(
            _task_transition_capsule_fallback(task, resolved_execution)
        )
    return resolve_transition_capsule_snapshot(payload)


def resolve_task_handoff_json_ref(
    task: Dict[str, Any],
    *,
    root: Path,
    handoffs_dir: Optional[Path] = None,
    execution: Optional[Dict[str, Any]] = None,
    transition_capsule: Optional[Dict[str, object]] = None,
) -> str:
    """Return the canonical handoff JSON ref for one task continuity read."""
    resolved_execution = (
        execution
        if execution is not None
        else current_execution_for_task(str(task.get('id') or '').strip()) or {}
    )
    task_id = str(task.get('id') or resolved_execution.get('task_id') or '').strip()
    return resolve_handoff_json_ref_fields(
        task,
        resolved_execution,
        derived=_derived_task_handoff_json_ref(
            task,
            resolved_execution,
            task_id=task_id,
            root=root,
            handoffs_dir=handoffs_dir,
            transition_capsule=transition_capsule,
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _task_transition_capsule_fallback(
    task: Dict[str, Any],
    execution: Dict[str, Any],
) -> Dict[str, object]:
    """Return one compatibility payload for task transition fallback reads."""
    task_capsule = resolve_transition_capsule_snapshot(task)
    execution_capsule = resolve_transition_capsule_snapshot(execution)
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
        'checkout_root': execution_capsule.get('checkout_root')
        or execution.get('checkout_root')
        or '',
        'checkout_branch': execution_capsule.get('checkout_branch')
        or execution.get('checkout_branch')
        or '',
        'checkout_kind': execution_capsule.get('checkout_kind')
        or execution.get('checkout_kind')
        or '',
        'primary_root': execution_capsule.get('primary_root')
        or execution.get('primary_root')
        or '',
        'primary_expected_branch': execution_capsule.get('primary_expected_branch')
        or execution.get('primary_expected_branch')
        or '',
        'expected_checkout_root': execution_capsule.get('expected_checkout_root')
        or execution.get('expected_checkout_root')
        or '',
    }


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
>>>>>>> dev
    if isinstance(transition_capsule, dict) and transition_capsule:
        sources = ({'transition_capsule': transition_capsule}, *sources)
    for source in sources:
        if not transition_capsule_has_handoff(source):
            continue
        return path_ref(handoff_json_path(task_id, handoffs_dir=handoffs_dir), root=root)
    return ''
