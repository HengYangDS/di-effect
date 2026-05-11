"""Task handoff convergence validation.

Responsibility: verify written handoff payloads and task-execution registry state converge.
Usage: imported by ``tasking.handoffs`` after handoff artifacts are persisted.
Boundary: post-write validation only; command orchestration and report rendering stay in handoffs.py.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.commands.tasking.handoff.capsule import (
    handoff_contract_field_mismatch,
)
from di_effect_cli.control_plane.state.analysis.closeout.plan import (
    resolve_transition_closeout_plan,
)
from di_effect_contracts.repo.transitions.capsule.fields import (
    TRANSITION_CAPSULE_CLOSEOUT_REQUIRED_FIELDS,
)
from di_effect_contracts.repo.transitions.capsule.normalization import (
    resolve_transition_capsule_snapshot,
)
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.normalize.tokens.text import text_token_is
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping

# ============================================================================
# Private Helpers
# ============================================================================


def _handoff_payload_convergence_error(
    *,
    task_id: str,
    markdown_path: Path,
    json_path: Path,
    expected_payload: Dict[str, object],
    execution_id: str,
) -> str:
    """Return one handoff payload projection error, if present."""
    payload, payload_error = _load_written_handoff_payload(
        task_id=task_id,
        markdown_path=markdown_path,
        json_path=json_path,
    )
    if payload is None:
        return payload_error
    capsule = mapping_payload(payload.get('transition_capsule'))
    if not capsule:
        return f'Handoff convergence failed for {task_id}: transition capsule missing.'
    execution_error = _handoff_written_execution_error(
        task_id=task_id,
        payload=payload,
        capsule=capsule,
        execution_id=execution_id,
    )
    if execution_error:
        return execution_error
    closeout_error = _handoff_capsule_closeout_error(task_id=task_id, capsule=capsule)
    if closeout_error:
        return closeout_error
    return _handoff_payload_contract_error(
        task_id=task_id,
        payload=payload,
        capsule=capsule,
        expected_payload=expected_payload,
    )


def _load_written_handoff_payload(
    *,
    task_id: str,
    markdown_path: Path,
    json_path: Path,
) -> Tuple[Optional[Dict[str, object]], str]:
    if not markdown_path.is_file():
        return None, f'Handoff convergence failed for {task_id}: markdown missing.'
    if not json_path.is_file():
        return None, f'Handoff convergence failed for {task_id}: json missing.'
    try:
        return load_json_mapping(json_path), ''
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return None, f'Handoff convergence failed for {task_id}: json unreadable.'


def _handoff_written_execution_error(
    *,
    task_id: str,
    payload: Dict[str, object],
    capsule: Dict[str, object],
    execution_id: str,
) -> str:
    if text_token(payload.get('execution_id')) != execution_id:
        return f'Handoff convergence failed for {task_id}: json execution mismatch.'
    if text_token(capsule.get('execution_id')) != execution_id:
        return f'Handoff convergence failed for {task_id}: capsule execution mismatch.'
    return ''


def _handoff_capsule_closeout_error(
    *,
    task_id: str,
    capsule: Dict[str, object],
    handoff_json_ref: str = '',
) -> str:
    gap_fields = _handoff_capsule_closeout_gap_fields(
        task_id=task_id,
        capsule=capsule,
        handoff_json_ref=handoff_json_ref,
    )
    if not gap_fields:
        return ''
    return 'Handoff convergence failed for {}: capsule missing closeout fields {}.'.format(
        task_id,
        ', '.join(gap_fields),
    )


def _handoff_capsule_closeout_gap_fields(
    *,
    task_id: str,
    capsule: Dict[str, object],
    handoff_json_ref: str = '',
) -> List[str]:
    closeout_plan = resolve_transition_closeout_plan(
        capsule,
        task_id=task_id,
        handoff_json_ref=handoff_json_ref,
        handoff_ready=True,
    )
    return list_tokens(closeout_plan.get('closeout_gap_fields'))


def _handoff_payload_contract_error(
    *,
    task_id: str,
    payload: Dict[str, object],
    capsule: Dict[str, object],
    expected_payload: Dict[str, object],
) -> str:
    for field in TRANSITION_CAPSULE_CLOSEOUT_REQUIRED_FIELDS:
        detail = handoff_contract_field_mismatch(
            task_id=task_id,
            actual_source=payload,
            expected_source=expected_payload,
            field=field,
            detail_prefix='json',
        )
        if detail:
            return detail
        detail = handoff_contract_field_mismatch(
            task_id=task_id,
            actual_source=capsule,
            expected_source=expected_payload,
            field=field,
            detail_prefix='capsule',
        )
        if detail:
            return detail
    return ''


def _handoff_execution_convergence_error(
    *,
    task_id: str,
    execution: Dict,
    execution_id: str,
    handoff_json_ref: str,
    expected_payload: Dict[str, object],
) -> str:
    """Return one execution-registry convergence error for the written handoff."""
    capsule = mapping_payload(resolve_transition_capsule_snapshot(execution))
    if text_token(execution.get('execution_id')) != execution_id:
        return f'Handoff convergence failed for {task_id}: execution registry mismatch.'
    if not text_token_is(execution.get('disposition'), 'handoff'):
        return f'Handoff convergence failed for {task_id}: execution registry is not handoff.'
    if text_token(capsule.get('execution_id')) != execution_id:
        return f'Handoff convergence failed for {task_id}: execution capsule mismatch.'
    if text_token(execution.get('handoff_json_ref')) != handoff_json_ref:
        return f'Handoff convergence failed for {task_id}: execution handoff json ref mismatch.'
    gap_fields = _handoff_capsule_closeout_gap_fields(
        task_id=task_id,
        capsule=capsule,
        handoff_json_ref=handoff_json_ref,
    )
    if gap_fields:
        return 'Handoff convergence failed for {}: execution capsule missing closeout fields {}.'.format(
            task_id,
            ', '.join(gap_fields),
        )
    for field in TRANSITION_CAPSULE_CLOSEOUT_REQUIRED_FIELDS:
        detail = handoff_contract_field_mismatch(
            task_id=task_id,
            actual_source=capsule,
            expected_source=expected_payload,
            field=field,
            detail_prefix='execution capsule',
        )
        if detail:
            return detail
    return ''
