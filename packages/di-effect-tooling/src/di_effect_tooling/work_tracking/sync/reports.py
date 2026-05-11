"""Work-tracking sync report builders.

Responsibility: build stable reconcile/projection report payloads and exit-code decisions.
Usage: import from concrete sync command owners after planning/applying provider-neutral actions.
Boundary: report shaping only; provider state loading and mutation planning live in `runtime`.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Dict
from typing import Mapping
from typing import Sequence
from typing import cast

from di_effect_core.normalize.numbers import normalize_int
from di_effect_tooling.work_tracking.reporting import build_work_tracking_report_payload
from di_effect_tooling.work_tracking.sync.runtime import state_error_records

# ============================================================================
# Public API
# ============================================================================


def build_reconcile_report(
    *,
    source_provider: str,
    target_provider: str,
    source_tasks: Mapping[str, Mapping[str, object]],
    target_tasks: Mapping[str, Mapping[str, object]],
    source_metadata: Mapping[str, object],
    target_metadata: Mapping[str, object],
    diffs: Sequence[Mapping[str, object]],
) -> Dict[str, object]:
    """Build the canonical reconcile report payload."""
    errors = state_error_records(
        {
            source_provider: source_metadata,
            target_provider: target_metadata,
        }
    )
    drift_count = len(diffs)
    summary = {
        'status': 'error' if errors else 'drift' if drift_count else 'ok',
        'drift_count': drift_count,
        'errors': list(errors),
    }
    return build_work_tracking_report_payload(
        {
            'summary': summary,
            'diffs': [dict(item) for item in diffs],
            'source_state_metadata': dict(source_metadata),
            'target_state_metadata': dict(target_metadata),
        },
        mapping_fields=('summary', 'source_state_metadata', 'target_state_metadata'),
        list_fields=('diffs',),
        input_source={
            'source_provider': source_provider,
            'target_provider': target_provider,
            'source_task_count': len(source_tasks),
            'target_task_count': len(target_tasks),
        },
        input_str_fields=('source_provider', 'target_provider'),
        input_int_fields=('source_task_count', 'target_task_count'),
    )


def build_projection_report(  # noqa: PLR0913
    *,
    source_provider: str,
    target_provider: str,
    source_tasks: Mapping[str, Mapping[str, object]],
    target_tasks: Mapping[str, Mapping[str, object]],
    source_metadata: Mapping[str, object],
    target_metadata: Mapping[str, object],
    plan: Sequence[Mapping[str, object]],
    actions: Sequence[Mapping[str, object]],
    apply_requested: bool,
    apply_effective: bool,
    prune_stale: bool,
) -> Dict[str, object]:
    """Build the canonical projection report payload."""
    state_errors = state_error_records(
        {
            source_provider: source_metadata,
            target_provider: target_metadata,
        }
    )
    failed_actions = _failed_action_count(actions)
    metrics = {
        'planned_actions': len(plan),
        'executed_actions': len(actions) if apply_effective else 0,
        'failed_actions': failed_actions,
        'state_error_count': len(state_errors),
        'action_counts': _action_counts(plan),
    }
    summary = {
        'status': _projection_status(
            state_error_count=len(state_errors),
            failed_actions=failed_actions,
            planned_actions=len(plan),
            apply_effective=apply_effective,
        ),
        'planned_actions': len(plan),
        'failed_actions': failed_actions,
        'state_error_count': len(state_errors),
        'errors': list(state_errors),
    }
    return build_work_tracking_report_payload(
        {
            'apply': bool(apply_effective),
            'summary': summary,
            'metrics': metrics,
            'plan': [dict(item) for item in plan],
            'actions': [dict(item) for item in actions],
            'source_state_metadata': dict(source_metadata),
            'target_state_metadata': dict(target_metadata),
        },
        bool_fields=('apply',),
        mapping_fields=('summary', 'metrics', 'source_state_metadata', 'target_state_metadata'),
        list_fields=('plan', 'actions'),
        input_source={
            'source_provider': source_provider,
            'target_provider': target_provider,
            'source_task_count': len(source_tasks),
            'target_task_count': len(target_tasks),
            'apply_requested': bool(apply_requested),
            'apply_effective': bool(apply_effective),
            'prune_stale': bool(prune_stale),
        },
        input_str_fields=('source_provider', 'target_provider'),
        input_int_fields=('source_task_count', 'target_task_count'),
        input_bool_fields=('apply_requested', 'apply_effective', 'prune_stale'),
    )


def projection_exit_code(payload: Mapping[str, object]) -> int:
    """Return the exit code for a projection report."""
    summary = _mapping(payload.get('summary'))
    if normalize_int(summary.get('state_error_count')) > 0:
        return 1
    return 1 if normalize_int(summary.get('failed_actions')) else 0


def reconcile_exit_code(payload: Mapping[str, object], *, exit_on_drift: bool) -> int:
    """Return the exit code for a reconcile report."""
    summary = _mapping(payload.get('summary'))
    if summary.get('errors'):
        return 1
    if bool(exit_on_drift) and normalize_int(summary.get('drift_count')) > 0:
        return 1
    return 0


def report_summary(payload: Mapping[str, object]) -> Dict[str, object]:
    """Return the normalized summary mapping from one sync report."""
    return _mapping(payload.get('summary'))


# ============================================================================
# Private Helpers
# ============================================================================


def _failed_action_count(actions: Sequence[Mapping[str, object]]) -> int:
    return sum(
        1
        for item in actions
        if str(item.get('status') or '') == 'failed' or normalize_int(item.get('exit_code')) != 0
    )


def _action_counts(plan: Sequence[Mapping[str, object]]) -> Dict[str, int]:
    counts: Dict[str, int] = {}
    for item in plan:
        operation = str(item.get('operation') or 'unknown')
        counts[operation] = counts.get(operation, 0) + 1
    return dict(sorted(counts.items()))


def _projection_status(
    *,
    state_error_count: int,
    failed_actions: int,
    planned_actions: int,
    apply_effective: bool,
) -> str:
    if state_error_count:
        return 'blocked'
    if failed_actions:
        return 'error'
    if apply_effective:
        return 'applied'
    if planned_actions:
        return 'planned'
    return 'ok'


def _mapping(value: object) -> Dict[str, object]:
    return dict(cast(Mapping[str, object], value)) if isinstance(value, MappingABC) else {}
