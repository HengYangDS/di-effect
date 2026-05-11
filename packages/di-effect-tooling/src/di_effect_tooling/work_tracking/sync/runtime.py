"""Work-tracking sync runtime kernel.

Responsibility: load provider task state, compare canonical task fields, plan projection actions,
and build stable sync reports.
Usage: import from concrete sync command owners such as `project` and `reconcile`.
Boundary: provider-neutral sync logic only; CLI binding and artifact publication stay in callers.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from typing import Dict
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_BOOL_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import TASK_KERNEL_METADATA_LIST_FIELDS
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_bool
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.metadata.task_kernel import normalize_task_kernel_metadata_tokens
from di_effect_core.exceptions.configuration.config import ConfigError
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.work_tracking.tasks.model import DONE_STATUSES
from di_effect_tooling.work_tracking.tasks.routing import create_work_item
from di_effect_tooling.work_tracking.tasks.routing import load_work_item_state
from di_effect_tooling.work_tracking.tasks.routing import transition_work_item
from di_effect_tooling.work_tracking.tasks.routing import update_work_item

# ============================================================================
# Types and Constants
# ============================================================================

TaskRows = Dict[str, Dict[str, object]]
TaskStateSnapshot = Tuple[TaskRows, Dict[str, object]]
TaskDiff = Dict[str, object]
ProjectionAction = Dict[str, object]
ActionRecord = Dict[str, object]
TASK_SYNC_COMPARE_FIELDS = (
    'status',
    'title',
    'scope',
    'goal',
    'acceptance',
    'risk_budget',
    'responsible_agent_id',
    'commit_type',
    'files',
    'transitions',
    *TASK_KERNEL_METADATA_FIELDS,
)
_LIST_FIELDS = frozenset({'acceptance', 'files'})
_BOOL_FIELDS = frozenset(TASK_KERNEL_METADATA_BOOL_FIELDS)
_DEFAULT_CLOSE_STATUS = 'done'

# ============================================================================
# Public API
# ============================================================================


def load_task_state_snapshot(provider: str) -> TaskStateSnapshot:
    """Load one provider task-state snapshot with structured error metadata."""
    try:
        tasks, metadata = load_work_item_state(provider)
    except ConfigError as exc:
        return {}, _state_error_metadata(provider=provider, exc=exc)
    except RuntimeError as exc:
        return {}, _state_error_metadata(provider=provider, exc=exc)
    return _normalize_task_rows(tasks), _mapping(metadata)


def state_error_records(
    provider_metadata: Mapping[str, Mapping[str, object]],
) -> List[Dict[str, object]]:
    """Return state-load errors from provider metadata keyed by provider name."""
    errors: List[Dict[str, object]] = []
    for provider, metadata in provider_metadata.items():
        message = str(metadata.get('state_error') or '').strip()
        if not message:
            continue
        errors.append(
            {
                'provider': str(provider),
                'message': message,
                'category': str(metadata.get('state_error_category') or 'unknown'),
            }
        )
    return errors


def compare_task_states(
    *,
    source_tasks: Mapping[str, Mapping[str, object]],
    target_tasks: Mapping[str, Mapping[str, object]],
    max_diffs: int,
) -> List[TaskDiff]:
    """Compare source and target task states across canonical projection fields."""
    diffs: List[TaskDiff] = []
    for task_id in _ordered_union(source_tasks, target_tasks):
        if task_id not in source_tasks:
            diffs.append(_presence_diff(task_id, kind='missing_in_source'))
        elif task_id not in target_tasks:
            diffs.append(_presence_diff(task_id, kind='missing_in_target'))
        else:
            diffs.extend(
                _field_diffs(
                    task_id,
                    source=source_tasks[task_id],
                    target=target_tasks[task_id],
                )
            )
        if len(diffs) >= int(max_diffs):
            return diffs[: int(max_diffs)]
    return diffs


def build_projection_plan(
    *,
    source_tasks: Mapping[str, Mapping[str, object]],
    target_tasks: Mapping[str, Mapping[str, object]],
    prune_stale: bool,
) -> List[ProjectionAction]:
    """Build provider-neutral projection actions from source authority into target state."""
    actions: List[ProjectionAction] = []
    for task_id in sorted(source_tasks):
        source = source_tasks[task_id]
        target = target_tasks.get(task_id)
        if target is None:
            actions.append(_projection_action('create', task_id, source=source))
            continue
        fields = _changed_fields(source, target)
        if not fields:
            continue
        if _terminal_status(target) and not _terminal_status(source):
            operation = 'reopen'
        elif _terminal_status(source) and not _terminal_status(target):
            operation = 'close'
        else:
            operation = 'refresh'
        actions.append(
            _projection_action(
                operation,
                task_id,
                source=source,
                target=target,
                fields=fields,
            )
        )
    if prune_stale:
        for task_id in sorted(set(target_tasks) - set(source_tasks)):
            target = target_tasks[task_id]
            if not _terminal_status(target):
                actions.append(_projection_action('close', task_id, target=target))
    return actions


def changed_task_fields(
    *,
    current: Mapping[str, object],
    desired: Mapping[str, object],
) -> List[str]:
    """Return canonical task fields whose normalized values differ."""
    return _changed_fields(desired, current)


def preview_projection_actions(plan: Sequence[Mapping[str, object]]) -> List[ActionRecord]:
    """Return action records for a dry-run projection plan."""
    return [_action_record(action, status='planned', exit_code=0) for action in plan]


def apply_projection_actions(
    plan: Sequence[Mapping[str, object]],
    *,
    target_provider: str,
    responsible_agent_id: str,
) -> List[ActionRecord]:
    """Apply a projection plan to one target provider."""
    records: List[ActionRecord] = []
    for action in plan:
        records.append(
            _apply_projection_action(
                action,
                target_provider=target_provider,
                responsible_agent_id=responsible_agent_id,
            )
        )
    return records


# ============================================================================
# Private Helpers
# ============================================================================


def _normalize_task_rows(rows: Mapping[str, Mapping[str, object]]) -> TaskRows:
    normalized: TaskRows = {}
    for key, raw in rows.items():
        task_id = _task_id(key, raw)
        if not task_id:
            continue
        normalized[task_id] = _canonical_task_row(task_id, raw)
    return normalized


def _state_error_metadata(*, provider: str, exc: Exception) -> Dict[str, object]:
    return {
        'provider': str(provider),
        'state_error': str(exc),
        'state_error_category': 'unsupported' if isinstance(exc, ConfigError) else 'runtime',
    }


def _task_id(key: object, row: Mapping[str, object]) -> str:
    return str(row.get('task_id') or row.get('id') or key or '').strip()


def _canonical_task_row(task_id: str, row: Mapping[str, object]) -> Dict[str, object]:
    payload = {field: _field_value(row, field) for field in TASK_SYNC_COMPARE_FIELDS}
    payload['task_id'] = task_id
    payload['id'] = str(row.get('id') or task_id)
    payload['priority'] = _safe_int(row.get('priority'))
    payload['task_branch'] = str(row.get('task_branch') or '').strip()
    payload['depends_on'] = _string_list(row.get('depends_on_task_ids') or row.get('depends_on'))
    payload['context_ref'] = _string_list(row.get('context_refs') or row.get('context_ref'))
    payload['shared_files'] = _string_list(row.get('shared_files'))
    payload['shared_file_owner_task_id'] = str(row.get('shared_file_owner_task_id') or '').strip()
    payload['commit_cadence_minutes'] = _safe_int(row.get('commit_cadence_minutes'))
    return payload


def _field_value(row: Mapping[str, object], field: str) -> object:
    value = row.get(field)
    if field == 'transitions':
        return _mapping_list(value)
    if field in TASK_KERNEL_METADATA_LIST_FIELDS:
        return normalize_task_kernel_metadata_tokens(value)
    if field in _LIST_FIELDS:
        return _string_list(value)
    if field in _BOOL_FIELDS:
        return normalize_task_kernel_metadata_bool(value)
    if field == 'status':
        return str(value or 'next').strip().lower() or 'next'
    return str(value or '').strip()


def _ordered_union(
    source_tasks: Mapping[str, Mapping[str, object]],
    target_tasks: Mapping[str, Mapping[str, object]],
) -> Iterable[str]:
    return sorted(set(source_tasks) | set(target_tasks))


def _presence_diff(task_id: str, *, kind: str) -> TaskDiff:
    return {'task_id': task_id, 'kind': kind}


def _field_diffs(
    task_id: str,
    *,
    source: Mapping[str, object],
    target: Mapping[str, object],
) -> List[TaskDiff]:
    diffs: List[TaskDiff] = []
    for field in TASK_SYNC_COMPARE_FIELDS:
        source_value = _field_value(source, field)
        target_value = _field_value(target, field)
        if source_value == target_value:
            continue
        diffs.append(
            {
                'task_id': task_id,
                'kind': 'field_mismatch',
                'field': field,
                'source': source_value,
                'target': target_value,
            }
        )
    return diffs


def _changed_fields(
    source: Mapping[str, object],
    target: Mapping[str, object],
) -> List[str]:
    return [
        field
        for field in TASK_SYNC_COMPARE_FIELDS
        if _field_value(source, field) != _field_value(target, field)
    ]


def _projection_action(
    operation: str,
    task_id: str,
    *,
    source: Optional[Mapping[str, object]] = None,
    target: Optional[Mapping[str, object]] = None,
    fields: Optional[Sequence[str]] = None,
) -> ProjectionAction:
    return {
        'operation': operation,
        'task_id': task_id,
        'fields': list(fields or ()),
        'source': _mapping(source),
        'target': _mapping(target),
    }


def _terminal_status(task: Mapping[str, object]) -> bool:
    return str(task.get('status') or '').strip().lower() in DONE_STATUSES


def _apply_projection_action(
    action: Mapping[str, object],
    *,
    target_provider: str,
    responsible_agent_id: str,
) -> ActionRecord:
    operation = str(action.get('operation') or '').strip().lower()
    try:
        if operation == 'create':
            exit_code = create_work_item(
                _mutation_payload(action, responsible_agent_id=responsible_agent_id),
                provider=target_provider,
            )
            return _action_record(action, status='created', exit_code=exit_code)
        if operation == 'refresh':
            exit_code = update_work_item(
                _mutation_payload(action, responsible_agent_id=responsible_agent_id),
                provider=target_provider,
            )
            return _action_record(action, status='refreshed', exit_code=exit_code)
        if operation == 'reopen':
            return _transition_then_refresh(
                action,
                target_provider=target_provider,
                responsible_agent_id=responsible_agent_id,
                success_status='reopened',
            )
        if operation == 'close':
            exit_code = transition_work_item(
                _transition_payload(action, responsible_agent_id=responsible_agent_id),
                provider=target_provider,
            )
            return _action_record(action, status='closed', exit_code=exit_code)
    except Exception as exc:  # noqa: BLE001
        record = _action_record(action, status='failed', exit_code=1)
        record['error'] = str(exc)
        return record
    return _action_record(action, status='skipped', exit_code=0)


def _transition_then_refresh(
    action: Mapping[str, object],
    *,
    target_provider: str,
    responsible_agent_id: str,
    success_status: str,
) -> ActionRecord:
    transition_code = transition_work_item(
        _transition_payload(action, responsible_agent_id=responsible_agent_id),
        provider=target_provider,
    )
    if int(transition_code) != 0:
        return _action_record(action, status='failed', exit_code=int(transition_code))
    update_code = update_work_item(
        _mutation_payload(action, responsible_agent_id=responsible_agent_id),
        provider=target_provider,
    )
    return _action_record(
        action,
        status=success_status if int(update_code) == 0 else 'failed',
        exit_code=int(update_code),
    )


def _mutation_payload(
    action: Mapping[str, object],
    *,
    responsible_agent_id: str,
) -> RuntimeNamespace:
    source = _mapping(action.get('source')) or _mapping(action.get('target'))
    agent_id = _responsible_agent_id(responsible_agent_id)
    payload: Dict[str, object] = {
        'agent': agent_id,
        'task_id': str(action.get('task_id') or source.get('task_id') or ''),
        'title': str(source.get('title') or source.get('task_id') or action.get('task_id') or ''),
        'goal': str(source.get('goal') or ''),
        'scope': str(source.get('scope') or ''),
        'acceptance': _string_list(source.get('acceptance')),
        'files': _string_list(source.get('files')),
        'priority': _safe_int(source.get('priority')),
        'risk_budget': str(source.get('risk_budget') or ''),
        'status': str(source.get('status') or 'next'),
        'responsible_agent_id': agent_id,
        'commit_type': str(source.get('commit_type') or ''),
        'task_branch': str(source.get('task_branch') or ''),
        'depends_on': _string_list(source.get('depends_on')),
        'context_ref': _string_list(source.get('context_ref')),
        'shared_files': _string_list(source.get('shared_files')),
        'shared_file_owner_task_id': str(source.get('shared_file_owner_task_id') or ''),
        'commit_cadence_minutes': _safe_int(source.get('commit_cadence_minutes')),
        'transitions': _mapping_list(source.get('transitions')),
        'files_from_git': False,
    }
    payload.update(_mapping(normalize_task_kernel_metadata_snapshot(source)))
    return RuntimeNamespace(**payload)


def _transition_payload(
    action: Mapping[str, object],
    *,
    responsible_agent_id: str,
) -> RuntimeNamespace:
    source = _mapping(action.get('source'))
    status = str(source.get('status') or _DEFAULT_CLOSE_STATUS).strip().lower()
    return RuntimeNamespace(
        agent=_responsible_agent_id(responsible_agent_id),
        task_id=str(action.get('task_id') or source.get('task_id') or ''),
        status=status or _DEFAULT_CLOSE_STATUS,
        reason='work-tracking projection',
    )


def _responsible_agent_id(value: str) -> str:
    return str(value or os.environ.get('AGENT_ID') or 'work-tracking-projection').strip()


def _action_record(
    action: Mapping[str, object],
    *,
    status: str,
    exit_code: int,
) -> ActionRecord:
    operation = str(action.get('operation') or '').strip().lower()
    code = int(exit_code)
    return {
        'operation': operation,
        'task_id': str(action.get('task_id') or ''),
        'status': 'failed' if code else status,
        'exit_code': code,
        'fields': _string_list(action.get('fields')),
    }


def _mapping(value: object) -> Dict[str, object]:
    if not isinstance(value, Mapping):
        return {}
    return {str(key): item for key, item in value.items()}


def _string_list(value: object) -> List[str]:
    if isinstance(value, str):
        rows = value.split(',')
    elif isinstance(value, (list, tuple)):
        rows = list(value)
    else:
        rows = []
    normalized: List[str] = []
    seen = set()
    for item in rows:
        token = str(item).strip()
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _mapping_list(value: object) -> List[Dict[str, object]]:
    if not isinstance(value, (list, tuple)):
        return []
    return [_mapping(item) for item in value if isinstance(item, Mapping)]


def _safe_int(value: object) -> int:
    if value is None or isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return 0
