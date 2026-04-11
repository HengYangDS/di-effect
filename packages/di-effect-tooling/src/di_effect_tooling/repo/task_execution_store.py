"""Task-execution registry storage helpers.

Responsibility: Persist, normalize, and resolve shared task-execution records for local tooling.
Usage: Import from task-execution readers or mutation entrypoints that need registry-backed state.
Boundary: Owns execution-registry file IO and locking only under the shared control-plane runtime.
"""

# ============================================================================
# Imports
# ============================================================================

import json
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

from di_effect_tooling.repo._task_execution_store_support import _coerce_object_dict
from di_effect_tooling.repo._task_execution_store_support import _runtime_resolution_root
from di_effect_tooling.repo.control_plane_runtime import resolve_agents_runtime_dir

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'active_execution_for_task',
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
_READ_RETRY_ATTEMPTS = 3
_READ_RETRY_DELAY_SECONDS = 0.05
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

# ============================================================================
# Public API
# ============================================================================


def load_executions(
    *,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> Dict[str, Dict[str, Any]]:
    """Load normalized execution records.

    Args:
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Registry path override.

    Returns:
        Dict[str, Dict[str, Any]]: Records keyed by execution id.
    """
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


def active_execution_for_task(
    task_id: str,
    *,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    """Return the active execution for one task.

    Args:
        task_id (str): Task identifier.
        executions (Optional[Dict[str, Dict[str, Any]]]): Preloaded records.
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Registry path override.

    Returns:
        Optional[Dict[str, Any]]: Active task execution record, if any.
    """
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


def execution_registry_path(root: Path) -> Path:
    """Return the execution-registry path.

    Args:
        root (Path): Repository root.

    Returns:
        Path: Resolved execution-registry JSON path.
    """
    return resolve_agents_runtime_dir(Path(root).resolve()) / 'executions.json'


def execution_registry_lock_path(root: Path) -> Path:
    """Return the execution-registry lock path.

    Args:
        root (Path): Repository root.

    Returns:
        Path: Resolved execution-registry lock path.
    """
    return resolve_agents_runtime_dir(Path(root).resolve()) / '.lock'


def execution_id_for_task(
    task_id: str,
    *,
    executions: Optional[Dict[str, Dict[str, Any]]] = None,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> str:
    """Return the active execution id for one task.

    Args:
        task_id (str): Task identifier.
        executions (Optional[Dict[str, Dict[str, Any]]]): Preloaded records.
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Registry path override.

    Returns:
        str: Active execution id, or an empty string.
    """
    record = active_execution_for_task(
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
    """Persist one execution transition payload.

    Args:
        task_id (str): Task identifier.
        explicit_execution_id (str): Explicit execution id override.
        disposition (str): Target execution disposition.
        payload (Dict[str, Any]): Additional normalized fields.
        create_missing (bool): Whether a new record may be created.
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Registry path override.
        lock_path (Optional[Path]): Lock path override.

    Returns:
        Optional[Dict[str, Any]]: Persisted record, or ``None`` when creation is disabled.

    Raises:
        RuntimeError: If task or disposition is empty, or binding invariants fail.
    """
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
        records = registry.get('executions')
        if not isinstance(records, dict):
            records = {}
            registry['executions'] = records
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
        registry['executions'] = normalized_records
        _write_registry(resolved_registry_path, registry)
        return dict(normalized_records[record['execution_id']])


# ============================================================================
# Private Helpers
# ============================================================================


class _FileLock:
    """File-based lock with stale-lock cleanup."""

    def __init__(self, path: Path, timeout: int = _LOCK_WAIT_SECONDS) -> None:
        """Initialize one registry file lock.

        Args:
            path (Path): Lockfile path.
            timeout (int): Maximum wait time in seconds.
        """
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
        """Acquire the registry lock, removing stale lockfiles when needed.

        Raises:
            TimeoutError: If the lock cannot be acquired before the timeout expires.
        """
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
                    json.dumps({'pid': os.getpid(), 'ts': _now_ts()}, ensure_ascii=True) + '\n'
                )
            self._acquired = True
            return

    def release(self) -> None:
        """Release the registry lock if this instance currently owns it."""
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
    """Return the selected existing record or a new shell.

    Args:
        task_id (str): Task identifier.
        records (Dict[str, Dict[str, Any]]): Normalized records.
        explicit_execution_id (str): Explicit execution id override.
        create_missing (bool): Whether a new record may be created.

    Returns:
        Optional[Dict[str, Any]]: Selected or synthesized record, or ``None``.

    Raises:
        RuntimeError: If the explicit execution id is bound to another task.
    """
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
    active_execution = active_execution_for_task(task_id, executions=records)
    if active_execution is not None:
        disposition = str(active_execution.get('disposition') or '').strip()
        if disposition in _RESUMABLE_DISPOSITIONS:
            return dict(active_execution)
        if not create_missing:
            return dict(active_execution)
    if not create_missing:
        return None
    latest_id = _latest_execution_id(task_id, records)
    return {
        'execution_id': latest_id or uuid.uuid4().hex,
        'task_id': task_id,
    }


def _assert_mutable_uniqueness(records: Dict[str, Dict[str, Any]]) -> None:
    """Raise when more than one mutable execution exists for the same task.

    Args:
        records (Dict[str, Dict[str, Any]]): Normalized records.

    Raises:
        RuntimeError: If a task has more than one mutable record.
    """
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
    """Return the latest execution id for one task.

    Args:
        task_id (str): Task identifier.
        records (Dict[str, Dict[str, Any]]): Normalized records.

    Returns:
        str: Latest execution id, or an empty string.
    """
    candidates = [
        record for record in records.values() if str(record.get('task_id') or '').strip() == task_id
    ]
    if not candidates:
        return ''
    return str(_latest_record(candidates).get('execution_id') or '').strip()


def _latest_record(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Return the latest record by stable timestamp ordering.

    Args:
        records (Sequence[Dict[str, Any]]): Candidate records.

    Returns:
        Dict[str, Any]: Latest record.
    """
    return max(
        records,
        key=lambda item: (
            str(item.get('updated') or '').strip(),
            str(item.get('created') or '').strip(),
            str(item.get('execution_id') or '').strip(),
        ),
    )


def _normalize_record(execution_id: str, raw: object) -> Dict[str, Any]:
    """Return one normalized execution record.

    Args:
        execution_id (str): Fallback execution id.
        raw (object): Raw execution payload.

    Returns:
        Dict[str, Any]: Normalized record.
    """
    data = _coerce_object_dict(raw)
    return {
        'execution_id': str(data.get('execution_id') or execution_id).strip() or execution_id,
        'task_id': str(data.get('task_id') or '').strip(),
        'created': str(data.get('created') or '').strip(),
        'updated': str(data.get('updated') or '').strip(),
        'disposition': str(data.get('disposition') or '').strip(),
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
        'replay_status': str(data.get('replay_status') or '').strip(),
        'replay_conflict_paths': _normalize_text_list(data.get('replay_conflict_paths')),
        'replay_failure_detail': str(data.get('replay_failure_detail') or '').strip(),
    }


def _normalize_text_list(values: object) -> Tuple[str, ...]:
    """Return a stable tuple of unique non-empty strings.

    Args:
        values (object): Candidate list-like payload.

    Returns:
        Tuple[str, ...]: Stable tuple of unique strings.
    """
    if not isinstance(values, (list, tuple)):
        return ()
    normalized = []
    for item in values:
        token = str(item or '').strip()
        if token and token not in normalized:
            normalized.append(token)
    return tuple(normalized)


def _read_registry(path: Path) -> Dict[str, Any]:
    """Read the execution registry JSON payload.

    Args:
        path (Path): Execution-registry JSON path.

    Returns:
        Dict[str, Any]: Registry payload with an ``executions`` mapping.
    """
    payload = _coerce_object_dict(_read_json(path))
    executions = payload.get('executions')
    if not isinstance(executions, dict):
        payload['executions'] = {}
    return payload


def _ensure_registry_layout(path: Path) -> None:
    """Ensure the registry parent directory exists.

    Args:
        path (Path): Execution-registry JSON path.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        _write_registry(path, {'executions': {}})


def _write_registry(path: Path, payload: Dict[str, Any]) -> None:
    """Persist the execution registry JSON payload.

    Args:
        path (Path): Execution-registry JSON path.
        payload (Dict[str, Any]): Registry payload.
    """
    _write_json(path, payload)


def _resolve_registry_path(
    *,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    registry_path: Optional[Path] = None,
) -> Path:
    """Resolve the registry path for the current repo context.

    Args:
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        registry_path (Optional[Path]): Registry path override.

    Returns:
        Path: Resolved execution-registry JSON path.
    """
    if registry_path is not None:
        return Path(registry_path).resolve()
    runtime_root = resolve_agents_runtime_dir(
        _runtime_resolution_root(root=root, current_root=current_root),
        current_root=current_root,
    )
    return Path(runtime_root).resolve() / 'executions.json'


def _resolve_lock_path(
    *,
    root: Optional[Path] = None,
    current_root: Optional[Path] = None,
    lock_path: Optional[Path] = None,
) -> Path:
    """Resolve the registry lock path for the current repo context.

    Args:
        root (Optional[Path]): Repo-root override.
        current_root (Optional[Path]): Checkout-root override.
        lock_path (Optional[Path]): Lock path override.

    Returns:
        Path: Resolved execution-registry lock path.
    """
    if lock_path is not None:
        return Path(lock_path).resolve()
    runtime_root = resolve_agents_runtime_dir(
        _runtime_resolution_root(root=root, current_root=current_root),
        current_root=current_root,
    )
    return Path(runtime_root).resolve() / '.lock'


def _lock_is_stale(path: Path) -> bool:
    """Return whether the lock file is older than the stale threshold.

    Args:
        path (Path): Execution-registry lock path.

    Returns:
        bool: ``True`` when the lock is stale.
    """
    try:
        age = time.time() - path.stat().st_mtime
    except OSError:
        return False
    return age > _LOCK_TTL_SECONDS


def _now_ts() -> str:
    """Return one ISO-8601 UTC timestamp.

    Returns:
        str: Current UTC timestamp without fractional seconds.
    """
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _read_json(path: Path) -> object:
    """Read one JSON file.

    Args:
        path (Path): JSON file path.

    Returns:
        object: Parsed payload, or an empty execution registry when the file is missing.

    Raises:
        RuntimeError: If repeated reads still produce invalid JSON.
    """
    for attempt in range(_READ_RETRY_ATTEMPTS):
        try:
            with path.open('r', encoding='utf-8') as handle:
                return json.load(handle)
        except FileNotFoundError:
            return {'executions': {}}
        except json.JSONDecodeError as exc:
            if attempt + 1 >= _READ_RETRY_ATTEMPTS:
                message = 'Execution registry is unreadable: {0}'.format(path)
                raise RuntimeError(message) from exc
            time.sleep(_READ_RETRY_DELAY_SECONDS)
    return {'executions': {}}


def _write_json(path: Path, payload: Dict[str, Any]) -> None:
    """Write one JSON file with stable formatting.

    Args:
        path (Path): JSON file path.
        payload (Dict[str, Any]): JSON payload.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name('{0}.{1}.tmp'.format(path.name, uuid.uuid4().hex))
    try:
        with tmp_path.open('w', encoding='utf-8', newline='\n') as handle:
            json.dump(payload, handle, indent=2, sort_keys=True, ensure_ascii=True)
            handle.write('\n')
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(str(tmp_path), str(path))
    finally:
        with suppress(FileNotFoundError):
            tmp_path.unlink()
