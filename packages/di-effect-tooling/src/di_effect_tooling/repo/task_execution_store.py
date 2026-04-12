"""Task-execution registry storage helpers.

Responsibility: Persist, normalize, and resolve shared task-execution records for local tooling.
Usage: Import from task-execution readers or mutation entrypoints that need registry-backed state.
Boundary: Owns execution-registry file IO and locking only under the shared control-plane runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
import uuid
from contextlib import suppress
from datetime import datetime
from datetime import timezone
from pathlib import Path
from types import TracebackType
from typing import Any
from typing import Dict
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Type

from di_effect_contracts.repo.transition_capsule import normalize_transition_capsule_patch
from di_effect_contracts.repo.transition_capsule import resolve_handoff_json_ref_fields
from di_effect_contracts.repo.transition_capsule import resolve_transition_capsule_snapshot
<<<<<<< HEAD
||||||| cdf0a5b61
=======

>>>>>>> dev
from di_effect_stdlib.config.loaders.files import dump_json_mapping
from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_mapping
from di_effect_tooling.repo.control_plane_runtime import resolve_agents_runtime_dir

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'current_execution_for_task',
    'execution_id_for_task',
    'execution_registry_lock_path',
    'execution_registry_path',
    'load_executions',
    'upsert_task_execution_record',
]

# ============================================================================
# Types and Constants
# ============================================================================

_LOCK_TTL_SECONDS = 30
_LOCK_WAIT_SECONDS = 5
_LOCK_POLL_SECONDS = 0.1
_MUTABLE_DISPOSITIONS = frozenset(
    (
        'active',
        'handoff',
        'preserved',
        'replay_conflicted',
    )
)
_RESUMABLE_DISPOSITIONS = frozenset(
    (
        'active',
        'handoff',
        'preserved',
        'replay_conflicted',
    )
)
_STORAGE_REQUIRED_FIELDS = (
    'execution_id',
    'task_id',
    'created',
    'updated',
    'disposition',
)
_STORAGE_OPTIONAL_TEXT_FIELDS = (
    'handoff_json_ref',
    'replay_status',
    'replay_failure_detail',
)

# ============================================================================
# Public API
# ============================================================================


def load_executions(
    *,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> Dict[str, Dict[str, Any]]:
    """Load normalized execution records keyed by execution id."""
    registry = _read_registry(
        path=_resolve_registry_path(
            root=root,
            current_root=current_root,
            registry_path=registry_path,
        )
    )
    records = registry.get('executions')
    if not isinstance(records, dict):
        return {}
    normalized = {}
    for execution_id, raw in records.items():
        normalized[str(execution_id)] = _normalize_record(str(execution_id), raw)
    return normalized


def current_execution_for_task(
    task_id: str,
    *,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Return the current execution for one task, preferring mutable state when present."""
    normalized_task_id = str(task_id or '').strip()
    if not normalized_task_id:
        return None
    records = (
        executions
        if executions is not None
        else load_executions(
            root=root,
            current_root=current_root,
            registry_path=registry_path,
        )
    )
    candidates = [
        record
        for record in records.values()
        if record.get('task_id') == normalized_task_id and record.get('disposition') != 'retired'
    ]
    if not candidates:
        return None
    mutable = [
        record
        for record in candidates
        if str(record.get('disposition') or '').strip() in _MUTABLE_DISPOSITIONS
    ]
    if mutable:
        return dict(_latest_record(mutable))
    return dict(_latest_record(candidates))


def execution_registry_path(root: Path, *, current_root: Optional[Path] = None) -> Path:
    """Return the execution-registry path for one explicit repository root."""
    return resolve_agents_runtime_dir(root=root, current_root=current_root) / 'executions.json'


def execution_registry_lock_path(root: Path, *, current_root: Optional[Path] = None) -> Path:
    """Return the execution-registry lock path for one explicit repository root."""
    return resolve_agents_runtime_dir(root=root, current_root=current_root) / '.lock'


def execution_id_for_task(
    task_id: str,
    *,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> str:
    """Return the current execution id for one task, if present."""
    record = current_execution_for_task(
        task_id,
        executions=executions,
        root=root,
        current_root=current_root,
        registry_path=registry_path,
    )
    if not record:
        return ''
    return str(record.get('execution_id') or '').strip()


def upsert_task_execution_record(
    task_id: str,
    *,
    explicit_execution_id: str,
    disposition: str,
    payload: Dict[str, Any],
    create_missing: bool = True,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
    lock_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Persist one normalized execution transition payload."""
    normalized_task_id = str(task_id or '').strip()
    if not normalized_task_id:
        raise RuntimeError('Execution task id cannot be empty.')
    normalized_execution_id = str(explicit_execution_id or '').strip()
    normalized_disposition = str(disposition or '').strip()
    if not normalized_disposition:
        raise RuntimeError('Execution disposition cannot be empty.')
    resolved_registry_path = _resolve_registry_path(
        root=root,
        current_root=current_root,
        registry_path=registry_path,
    )
    resolved_lock_path = _resolve_lock_path(
        root=root,
        current_root=current_root,
        lock_path=lock_path,
    )
    _ensure_registry_layout(resolved_registry_path)
    with _FileLock(resolved_lock_path):
        registry = _read_registry(resolved_registry_path)
        records = registry.setdefault('executions', {})
        normalized_records = {
            str(execution_id): _normalize_record(str(execution_id), raw)
            for execution_id, raw in records.items()
        }
        selected = _select_execution_record(
            normalized_task_id,
            normalized_records,
            explicit_execution_id=normalized_execution_id,
            create_missing=create_missing,
        )
        if selected is None:
            return None
        timestamp = _now_ts()
        record = dict(selected)
        if not record.get('execution_id'):
            record['execution_id'] = normalized_execution_id or uuid.uuid4().hex
        if not record.get('created'):
            record['created'] = timestamp
        record['updated'] = timestamp
        record['task_id'] = normalized_task_id
        record['disposition'] = normalized_disposition
        for key, value in payload.items():
            if value is None:
                continue
            token = str(value).strip() if isinstance(value, str) else value
            record[key] = token
        normalized_records[record['execution_id']] = _normalize_record(
            record['execution_id'],
            record,
        )
        _assert_mutable_uniqueness(normalized_records)
        registry['executions'] = {
            execution_id: _storage_record(normalized_record)
            for execution_id, normalized_record in normalized_records.items()
        }
        write_json_mapping(
            resolved_registry_path,
            registry,
            indent=2,
            ensure_ascii=True,
            sort_keys=True,
            ensure_parent=True,
        )
        return dict(normalized_records[record['execution_id']])


# ============================================================================
# Private Helpers
# ============================================================================


class _FileLock:
    """File-based lock with stale-lock cleanup."""

    def __init__(self, path: Path, timeout: int = _LOCK_WAIT_SECONDS) -> None:
        self._path = path
        self._timeout = timeout
        self._acquired = False

    def __enter__(self) -> '_FileLock':
        self.acquire()
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        self.release()

    def acquire(self) -> None:
        deadline = time.time() + self._timeout
        while True:
            try:
                fd = os.open(str(self._path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if time.time() > deadline:
                    raise TimeoutError('Lock timeout') from None
                if _lock_is_stale(self._path):
                    with suppress(OSError):
                        os.unlink(str(self._path))
                time.sleep(_LOCK_POLL_SECONDS)
                continue
            with os.fdopen(fd, 'w', encoding='ascii', newline='\n') as handle:
                handle.write(
                    dump_json_mapping(
                        {'pid': os.getpid(), 'ts': _now_ts()},
                        indent=None,
                        ensure_ascii=True,
                    )
                    + '\n'
                )
            self._acquired = True
            return

    def release(self) -> None:
        if not self._acquired:
            return
        with suppress(OSError):
            os.unlink(str(self._path))
        self._acquired = False


def _select_execution_record(
    task_id: str,
    records: Dict[str, Dict[str, Any]],
    *,
    explicit_execution_id: str,
    create_missing: bool,
) -> Optional[Dict[str, Any]]:
    """Return the selected existing record or a new shell."""
    if explicit_execution_id:
        selected = records.get(explicit_execution_id)
        if selected is None:
            if not create_missing:
                return None
            return {
                'execution_id': explicit_execution_id,
                'task_id': task_id,
            }
        if str(selected.get('task_id') or '').strip() != task_id:
            message = 'Execution id {0} is already bound to task {1}.'.format(
                explicit_execution_id,
                str(selected.get('task_id') or '').strip() or 'unknown',
            )
            raise RuntimeError(message)
        return dict(selected)
    current = current_execution_for_task(task_id, executions=records)
    if current is not None:
        disposition = str(current.get('disposition') or '').strip()
        if disposition in _RESUMABLE_DISPOSITIONS:
            return dict(current)
        if not create_missing:
            return dict(current)
    if not create_missing:
        return None
    latest_id = _latest_execution_id(task_id, records)
    return {
        'execution_id': latest_id or uuid.uuid4().hex,
        'task_id': task_id,
    }


def _assert_mutable_uniqueness(records: Dict[str, Dict[str, Any]]) -> None:
    """Raise when more than one mutable execution exists for the same task."""
    mutable: Dict[str, str] = {}
    for execution_id, record in records.items():
        task_id = str(record.get('task_id') or '').strip()
        disposition = str(record.get('disposition') or '').strip()
        if not task_id or disposition not in _MUTABLE_DISPOSITIONS:
            continue
        previous = mutable.get(task_id)
        if previous is not None and previous != execution_id:
            message = 'Task {0} has multiple mutable executions: {1}, {2}.'.format(
                task_id,
                previous,
                execution_id,
            )
            raise RuntimeError(message)
        mutable[task_id] = execution_id


def _latest_execution_id(task_id: str, records: Dict[str, Dict[str, Any]]) -> str:
    """Return the latest execution id for one task, if present."""
    candidates = [
        record for record in records.values() if str(record.get('task_id') or '').strip() == task_id
    ]
    if not candidates:
        return ''
    return str(_latest_record(candidates).get('execution_id') or '').strip()


def _latest_record(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Return the latest record by updated, created, and execution id ordering."""
    return max(
        records,
        key=lambda item: (
            str(item.get('updated') or '').strip(),
            str(item.get('created') or '').strip(),
            str(item.get('execution_id') or '').strip(),
        ),
    )


def _normalize_record(execution_id: str, raw: object) -> Dict[str, Any]:
    """Return one normalized execution record."""
    data = raw if isinstance(raw, dict) else {}
    transition_capsule = _resolve_execution_transition_capsule(execution_id, data)
    handoff_json_ref = resolve_handoff_json_ref_fields(data)
    return {
        'execution_id': str(data.get('execution_id') or execution_id).strip() or execution_id,
        'task_id': str(data.get('task_id') or '').strip(),
        'created': str(data.get('created') or '').strip(),
        'updated': str(data.get('updated') or '').strip(),
        'disposition': str(data.get('disposition') or '').strip(),
<<<<<<< HEAD
        'task_branch': str(transition_capsule.get('task_branch') or data.get('task_branch') or '')
        .strip(),
||||||| cdf0a5b61
        'task_branch': str(data.get('task_branch') or '').strip(),
        'agent_id': str(data.get('agent_id') or '').strip(),
        'checkout_root': str(data.get('checkout_root') or '').strip(),
        'checkout_branch': str(data.get('checkout_branch') or '').strip(),
        'checkout_kind': str(data.get('checkout_kind') or '').strip(),
        'primary_root': str(data.get('primary_root') or '').strip(),
        'primary_expected_branch': str(data.get('primary_expected_branch') or '').strip(),
        'expected_checkout_root': str(data.get('expected_checkout_root') or '').strip(),
        'handoff_ref': str(data.get('handoff_ref') or '').strip(),
        'handoff_json_ref': str(data.get('handoff_json_ref') or '').strip(),
        'handoff_next_action': str(data.get('handoff_next_action') or '').strip(),
        'handoff_updated': str(data.get('handoff_updated') or '').strip(),
=======
        'task_branch': str(
            transition_capsule.get('task_branch') or data.get('task_branch') or ''
        ).strip(),
>>>>>>> dev
        'agent_id': str(transition_capsule.get('actor_id') or data.get('agent_id') or '').strip(),
        'checkout_root': str(
            transition_capsule.get('checkout_root') or data.get('checkout_root') or ''
        ).strip(),
        'checkout_branch': str(
            transition_capsule.get('checkout_branch') or data.get('checkout_branch') or ''
        ).strip(),
        'checkout_kind': str(
            transition_capsule.get('checkout_kind') or data.get('checkout_kind') or ''
        ).strip(),
        'primary_root': str(
            transition_capsule.get('primary_root') or data.get('primary_root') or ''
        ).strip(),
        'primary_expected_branch': str(
            transition_capsule.get('primary_expected_branch')
            or data.get('primary_expected_branch')
            or ''
        ).strip(),
        'expected_checkout_root': str(
            transition_capsule.get('expected_checkout_root')
            or data.get('expected_checkout_root')
            or ''
        ).strip(),
        'handoff_json_ref': handoff_json_ref,
        'replay_status': str(data.get('replay_status') or '').strip(),
        'replay_conflict_paths': _normalize_text_list(data.get('replay_conflict_paths')),
        'replay_failure_detail': str(data.get('replay_failure_detail') or '').strip(),
        'transition_capsule': transition_capsule,
    }


def _storage_record(record: Dict[str, Any]) -> Dict[str, Any]:
    """Return the compact persisted execution record for one normalized runtime record."""
<<<<<<< HEAD
    payload = {
        field: str(record.get(field) or '').strip()
        for field in _STORAGE_REQUIRED_FIELDS
    }
    for field in _STORAGE_OPTIONAL_TEXT_FIELDS:
        token = str(record.get(field) or '').strip()
        if token:
            payload[field] = token
    replay_conflict_paths = list(_normalize_text_list(record.get('replay_conflict_paths')))
    if replay_conflict_paths:
        payload['replay_conflict_paths'] = replay_conflict_paths
    transition_capsule = normalize_transition_capsule_patch(record.get('transition_capsule'))
    if transition_capsule:
        payload['transition_capsule'] = transition_capsule
    return payload


def _resolve_execution_transition_capsule(
    execution_id: str,
    data: Dict[str, Any],
) -> Dict[str, object]:
    """Return one normalized transition capsule for an execution record."""
    payload = resolve_transition_capsule_snapshot(
        {
            **data,
            'execution_id': data.get('execution_id') or execution_id,
            'execution_disposition': data.get('execution_disposition') or data.get('disposition') or '',
        }
    )
    if not str(payload.get('execution_id') or '').strip():
        payload['execution_id'] = str(data.get('execution_id') or execution_id).strip() or execution_id
    if not str(payload.get('execution_disposition') or '').strip():
        payload['execution_disposition'] = str(data.get('disposition') or '').strip()
    if not str(payload.get('updated') or '').strip():
        payload['updated'] = str(data.get('updated') or '').strip()
    if not str(payload.get('actor_id') or '').strip():
        payload['actor_id'] = str(data.get('agent_id') or '').strip()
    if not str(payload.get('subject_kind') or '').strip() and str(data.get('task_id') or '').strip():
||||||| cdf0a5b61
=======
    payload = {field: str(record.get(field) or '').strip() for field in _STORAGE_REQUIRED_FIELDS}
    for field in _STORAGE_OPTIONAL_TEXT_FIELDS:
        token = str(record.get(field) or '').strip()
        if token:
            payload[field] = token
    replay_conflict_paths = list(_normalize_text_list(record.get('replay_conflict_paths')))
    if replay_conflict_paths:
        payload['replay_conflict_paths'] = replay_conflict_paths
    transition_capsule = normalize_transition_capsule_patch(record.get('transition_capsule'))
    if transition_capsule:
        payload['transition_capsule'] = transition_capsule
    return payload


def _resolve_execution_transition_capsule(
    execution_id: str,
    data: Dict[str, Any],
) -> Dict[str, object]:
    """Return one normalized transition capsule for an execution record."""
    payload = resolve_transition_capsule_snapshot(
        {
            **data,
            'execution_id': data.get('execution_id') or execution_id,
            'execution_disposition': data.get('execution_disposition')
            or data.get('disposition')
            or '',
        }
    )
    if not str(payload.get('execution_id') or '').strip():
        payload['execution_id'] = (
            str(data.get('execution_id') or execution_id).strip() or execution_id
        )
    if not str(payload.get('execution_disposition') or '').strip():
        payload['execution_disposition'] = str(data.get('disposition') or '').strip()
    if not str(payload.get('updated') or '').strip():
        payload['updated'] = str(data.get('updated') or '').strip()
    if not str(payload.get('actor_id') or '').strip():
        payload['actor_id'] = str(data.get('agent_id') or '').strip()
    if (
        not str(payload.get('subject_kind') or '').strip()
        and str(data.get('task_id') or '').strip()
    ):
>>>>>>> dev
        payload['subject_kind'] = 'task'
    if not str(payload.get('subject_id') or '').strip():
        payload['subject_id'] = str(data.get('task_id') or '').strip()
    return payload


def _normalize_text_list(values: object) -> Tuple[str, ...]:
    """Return a stable tuple of unique non-empty strings."""
    if not isinstance(values, (list, tuple)):
        return ()
    normalized = []
    for item in values:
        token = str(item or '').strip()
        if token and token not in normalized:
            normalized.append(token)
    return tuple(normalized)


def _read_registry(path: Path) -> Dict[str, Any]:
    """Read the execution registry JSON payload."""
    payload = _read_json(path)
    if not isinstance(payload, dict):
        return {'executions': {}}
    executions = payload.get('executions')
    if not isinstance(executions, dict):
        payload['executions'] = {}
    return payload


def _ensure_registry_layout(path: Path) -> None:
    """Ensure the registry parent directory exists."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        write_json_mapping(
            path,
            {'executions': {}},
            indent=2,
            ensure_ascii=True,
            sort_keys=True,
            ensure_parent=True,
        )


def _resolve_registry_path(
    *,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> Path:
    """Resolve the registry path for the current repo context."""
    if registry_path is not None:
        return Path(registry_path).resolve()
    runtime_root = resolve_agents_runtime_dir(root=root, current_root=current_root)
    return Path(runtime_root).resolve() / 'executions.json'


def _resolve_lock_path(
    *,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    lock_path: Optional[Path] = None,
) -> Path:
    """Resolve the registry lock path for the current repo context."""
    if lock_path is not None:
        return Path(lock_path).resolve()
    runtime_root = resolve_agents_runtime_dir(root=root, current_root=current_root)
    return Path(runtime_root).resolve() / '.lock'


def _lock_is_stale(path: Path) -> bool:
    """Return whether the lock file is older than the stale threshold."""
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > _LOCK_TTL_SECONDS


def _now_ts() -> str:
    """Return one ISO-8601 UTC timestamp."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _read_json(path: Path) -> object:
    """Read one JSON file."""
    try:
        return load_optional_json_mapping(path)
    except FileNotFoundError:
        return {'executions': {}}
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {'executions': {}}
