"""Local agent-session discovery for shared worktree protection.

Responsibility: detect concurrent agent app-server sessions anchored to one checkout root.
Usage: import from worktree governance checks or agent coordination guardrails.
Boundary: local process inspection only; no control-plane mutation.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import shutil
import time
from pathlib import Path
from typing import Any
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
from di_effect_tooling.repo.control_plane.paths import resolve_control_plane_runtime_dir
from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)
from di_effect_tooling.repo.runtime.process.snapshot import list_process_snapshot
from di_effect_tooling.repo.runtime.process.snapshot import resolve_process_cwd

# ============================================================================
# Types and Constants
# ============================================================================

_SESSION_COMMAND_PATTERNS = (
    ('codex-aarch64-apple-darwin', 'app-server'),
    (COMMAND_PLANE_PUBLIC_ENTRYPOINT, 'control-plane', 'watch'),
    (COMMAND_PLANE_PUBLIC_ENTRYPOINT, 'control-plane', 'autopilot'),
    ('di_effect_tooling.workflow.execution.agentic_workflow',),
)
_MAX_COMMAND_PREVIEW_LENGTH = 80
_TRUNCATED_COMMAND_PREVIEW_LENGTH = _MAX_COMMAND_PREVIEW_LENGTH - 3
_PROCESS_PARENT_COLUMN_COUNT = 2
_DEFAULT_WRITER_LEASE_TTL_MIN = 120
_ProcessSnapshot = Sequence[Tuple[int, str]]
_LeaseSnapshot = Sequence[Mapping[str, Any]]
_CwdResolver = Callable[[int], Optional[Path]]

# ============================================================================
# Public API
# ============================================================================


@frozen
class ActiveAgentSession:
    """One active local agent session bound to one checkout root."""

    pid: int
    command: str
    checkout_root: Path
    role: str


@frozen
class ActiveWriterLease:
    """One local writer lease bound to one checkout root."""

    task_id: str
    agent: str
    checkout_root: Path
    path: Path
    ttl_minutes: int
    age_seconds: int
    stale: bool


def list_active_agent_sessions(
    *,
    process_snapshot: Optional[_ProcessSnapshot] = None,
    cwd_resolver: Optional[_CwdResolver] = None,
    current_ancestor_pids: Optional[Sequence[int]] = None,
) -> List[ActiveAgentSession]:
    """Return active local agent sessions discoverable from the host process table."""
    snapshot = process_snapshot if process_snapshot is not None else list_process_snapshot()
    resolve_cwd = cwd_resolver if cwd_resolver is not None else resolve_process_cwd
    ancestry = set(current_ancestor_pids or _current_process_ancestry())
    sessions: List[ActiveAgentSession] = []
    seen_pids = set()
    for pid, command in snapshot:
        if pid in seen_pids or not _looks_like_agent_session(command):
            continue
        seen_pids.add(pid)
        cwd = resolve_cwd(pid)
        if cwd is None:
            continue
        sessions.append(
            ActiveAgentSession(
                pid=pid,
                command=str(command or '').strip(),
                checkout_root=cwd,
                role=_session_role(pid, cwd, ancestry),
            )
        )
    sessions.sort(
        key=lambda item: (item.checkout_root.as_posix(), item.role, item.pid, item.command)
    )
    return sessions


def list_checkout_writer_leases(
    checkout_root: Path,
    *,
    lease_snapshot: Optional[_LeaseSnapshot] = None,
    runtime_dir: Optional[Path] = None,
    current_time: Optional[float] = None,
) -> List[ActiveWriterLease]:
    """Return local writer leases bound to the requested checkout root."""
    root = _normalize_path(checkout_root)
    leases: List[ActiveWriterLease] = []
    for path, payload in _writer_lease_payloads(
        root,
        lease_snapshot=lease_snapshot,
        runtime_dir=runtime_dir,
    ):
        lease = _writer_lease_from_payload(path, payload, current_time=current_time)
        if lease is None or not _same_checkout_root(root, lease.checkout_root):
            continue
        leases.append(lease)
    leases.sort(key=lambda item: (item.stale, item.task_id, item.agent, item.path.as_posix()))
    return leases


def shared_checkout_writer_lease_conflicts(
    checkout_root: Path,
    *,
    current_agent_id: str = '',
    lease_snapshot: Optional[_LeaseSnapshot] = None,
    runtime_dir: Optional[Path] = None,
    current_time: Optional[float] = None,
) -> List[ActiveWriterLease]:
    """Return blocking active writer leases for one checkout root."""
    leases = list_checkout_writer_leases(
        checkout_root,
        lease_snapshot=lease_snapshot,
        runtime_dir=runtime_dir,
        current_time=current_time,
    )
    active = [lease for lease in leases if not lease.stale]
    agent = str(current_agent_id or '').strip()
    if len(active) > 1:
        return active
    if agent:
        return [lease for lease in active if lease.agent and lease.agent != agent]
    return []


def shared_checkout_session_conflicts(
    checkout_root: Path,
    *,
    process_snapshot: Optional[_ProcessSnapshot] = None,
    cwd_resolver: Optional[_CwdResolver] = None,
    current_ancestor_pids: Optional[Sequence[int]] = None,
) -> List[ActiveAgentSession]:
    """Return active agent sessions that currently share the requested checkout root."""
    root = _normalize_path(checkout_root)
    return [
        session
        for session in list_active_agent_sessions(
            process_snapshot=process_snapshot,
            cwd_resolver=cwd_resolver,
            current_ancestor_pids=current_ancestor_pids,
        )
        if _same_checkout_root(root, session.checkout_root)
    ]


def describe_shared_checkout_writer_conflict(
    checkout_root: Path,
    *,
    current_agent_id: str = '',
    lease_snapshot: Optional[_LeaseSnapshot] = None,
    runtime_dir: Optional[Path] = None,
    current_time: Optional[float] = None,
    process_snapshot: Optional[_ProcessSnapshot] = None,
    cwd_resolver: Optional[_CwdResolver] = None,
    current_ancestor_pids: Optional[Sequence[int]] = None,
) -> str:
    """Return a non-destructive writer-lease conflict for one checkout root."""
    leases = list_checkout_writer_leases(
        checkout_root,
        lease_snapshot=lease_snapshot,
        runtime_dir=runtime_dir,
        current_time=current_time,
    )
    conflicts = shared_checkout_writer_lease_conflicts(
        checkout_root,
        current_agent_id=current_agent_id,
        lease_snapshot=lease_snapshot,
        runtime_dir=runtime_dir,
        current_time=current_time,
    )
    if not conflicts:
        return ''
    stale_leases = [lease for lease in leases if lease.stale]
    session_diagnostics = describe_shared_checkout_session_diagnostics(
        checkout_root,
        process_snapshot=process_snapshot,
        cwd_resolver=cwd_resolver,
        current_ancestor_pids=current_ancestor_pids,
    )
    diagnostics_suffix = f' {session_diagnostics}' if session_diagnostics else ''
    stale_preview = _lease_group_preview(stale_leases) or 'none detected'
    return (
        f'Checkout {_normalize_path(checkout_root).as_posix()} has conflicting active writer '
        f'leases: {_lease_group_preview(conflicts)}. Stale writer leases: {stale_preview}. '
        'Release or move the active lease holder into a separate linked task worktree; stale lease '
        'takeover must be an explicit operator action after TTL expiry. This check never '
        f'terminates processes.{diagnostics_suffix}'
    )


def describe_shared_checkout_session_diagnostics(
    checkout_root: Path,
    *,
    process_snapshot: Optional[_ProcessSnapshot] = None,
    cwd_resolver: Optional[_CwdResolver] = None,
    current_ancestor_pids: Optional[Sequence[int]] = None,
) -> str:
    """Return non-blocking process diagnostics for agent sessions sharing one checkout."""
    sessions = shared_checkout_session_conflicts(
        checkout_root,
        process_snapshot=process_snapshot,
        cwd_resolver=cwd_resolver,
        current_ancestor_pids=current_ancestor_pids,
    )
    if not sessions:
        return ''
    current_sessions = [session for session in sessions if session.role == 'current']
    other_active = [session for session in sessions if session.role == 'active']
    stale_sessions = [session for session in sessions if session.role == 'stale']
    return (
        'Peer process diagnostics only: current session ancestry: {}; other active sessions: {}; '
        'stale sessions: {}. Process presence alone is not writer ownership.'
    ).format(
        _session_group_preview(current_sessions) or 'none detected',
        _session_group_preview(other_active) or 'none detected',
        _session_group_preview(stale_sessions) or 'none detected',
    )


def describe_shared_checkout_session_conflict(
    checkout_root: Path,
    *,
    current_agent_id: str = '',
    lease_snapshot: Optional[_LeaseSnapshot] = None,
    runtime_dir: Optional[Path] = None,
    current_time: Optional[float] = None,
    process_snapshot: Optional[_ProcessSnapshot] = None,
    cwd_resolver: Optional[_CwdResolver] = None,
    current_ancestor_pids: Optional[Sequence[int]] = None,
) -> str:
    """Return a writer conflict for compatibility with older session-guard callers."""
    return describe_shared_checkout_writer_conflict(
        checkout_root,
        current_agent_id=current_agent_id,
        lease_snapshot=lease_snapshot,
        runtime_dir=runtime_dir,
        current_time=current_time,
        process_snapshot=process_snapshot,
        cwd_resolver=cwd_resolver,
        current_ancestor_pids=current_ancestor_pids,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _writer_lease_payloads(
    checkout_root: Path,
    *,
    lease_snapshot: Optional[_LeaseSnapshot],
    runtime_dir: Optional[Path],
) -> List[Tuple[Path, Mapping[str, Any]]]:
    if lease_snapshot is not None:
        return [
            (
                Path(str(payload.get('path') or '{}.lock'.format(payload.get('task_id', 'lease')))),
                payload,
            )
            for payload in lease_snapshot
        ]
    base_dir = (
        Path(runtime_dir)
        if runtime_dir is not None
        else resolve_control_plane_runtime_dir(
            checkout_root,
            current_root=checkout_root,
        )
    )
    leases_dir = base_dir / 'leases'
    if not leases_dir.is_dir():
        return []
    payloads: List[Tuple[Path, Mapping[str, Any]]] = []
    for path in sorted(leases_dir.glob('*.lock')):
        try:
            payload = load_json_mapping(path, encoding='utf-8')
        except (OSError, TypeError, ValueError):
            continue
        payloads.append((path, payload))
    return payloads


def _writer_lease_from_payload(
    path: Path,
    payload: Mapping[str, Any],
    *,
    current_time: Optional[float],
) -> Optional[ActiveWriterLease]:
    checkout_root = str(payload.get('checkout_root') or '').strip()
    if not checkout_root:
        return None
    task_id = str(payload.get('task_id') or path.stem or 'unknown-task').strip()
    agent = str(payload.get('agent') or 'unknown').strip()
    ttl_minutes = _positive_int(payload.get('ttl_minutes'), default=_DEFAULT_WRITER_LEASE_TTL_MIN)
    age_seconds = _lease_age_seconds(path, payload, current_time=current_time)
    stale = bool(payload.get('stale')) or age_seconds > ttl_minutes * 60
    return ActiveWriterLease(
        task_id=task_id,
        agent=agent,
        checkout_root=_normalize_path(Path(checkout_root)),
        path=path,
        ttl_minutes=ttl_minutes,
        age_seconds=age_seconds,
        stale=stale,
    )


def _lease_age_seconds(
    path: Path,
    payload: Mapping[str, Any],
    *,
    current_time: Optional[float],
) -> int:
    if 'age_seconds' in payload:
        return max(0, _positive_int(payload.get('age_seconds'), default=0))
    try:
        now = time.time() if current_time is None else float(current_time)
        return max(0, int(now - path.stat().st_mtime))
    except (OSError, ValueError):
        return 0


def _positive_int(value: object, *, default: int) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        parsed = value
    elif isinstance(value, float):
        try:
            parsed = int(value)
        except (OverflowError, ValueError):
            return default
    elif isinstance(value, str):
        try:
            parsed = int(value)
        except ValueError:
            return default
    else:
        return default
    return parsed if parsed >= 0 else default


def _looks_like_agent_session(command: str) -> bool:
    normalized = ' '.join(str(command or '').strip().lower().split())
    if not normalized:
        return False
    for pattern in _SESSION_COMMAND_PATTERNS:
        if all(token in normalized for token in pattern):
            return True
    return False


def _session_role(pid: int, cwd: Path, current_ancestor_pids: set) -> str:
    if not cwd.exists():
        return 'stale'
    if pid in current_ancestor_pids:
        return 'current'
    return 'active'


def _current_process_ancestry() -> Tuple[int, ...]:
    parent_by_pid = _parent_process_map()
    ancestry = []
    pid = os.getpid()
    seen = set()
    while pid > 0 and pid not in seen:
        ancestry.append(pid)
        seen.add(pid)
        pid = parent_by_pid.get(pid, 0)
    return tuple(ancestry)


def _parent_process_map() -> Dict[int, int]:
    ps_executable = shutil.which('ps')
    if ps_executable is None:
        return {}
    try:
        result = run_command(
            [ps_executable, 'ax', '-o', 'pid=,ppid='],
            check=False,
            capture_output=True,
        )
    except (FileNotFoundError, OSError):
        return {}
    if not command_ok(result):
        return {}
    parents: Dict[int, int] = {}
    for raw_line in command_stdout(result).splitlines():
        tokens = raw_line.split()
        if len(tokens) < _PROCESS_PARENT_COLUMN_COUNT:
            continue
        try:
            parents[int(tokens[0])] = int(tokens[1])
        except ValueError:
            continue
    return parents


def _normalize_path(path: Path) -> Path:
    try:
        return Path(path).resolve()
    except OSError:
        return Path(path).absolute()


def _same_checkout_root(left: Path, right: Path) -> bool:
    return _normalize_path(left) == _normalize_path(right)


def _session_group_preview(sessions: Sequence[ActiveAgentSession]) -> str:
    return ', '.join(
        [
            'pid={} role={} {}'.format(
                session.pid,
                session.role,
                _command_preview(session.command),
            )
            for session in sessions
        ]
    )


def _lease_group_preview(leases: Sequence[ActiveWriterLease]) -> str:
    return ', '.join(
        [
            'task={} agent={} age={}s ttl={}m'.format(
                lease.task_id,
                lease.agent,
                lease.age_seconds,
                lease.ttl_minutes,
            )
            for lease in leases
        ]
    )


def _command_preview(command: str) -> str:
    normalized = ' '.join(str(command or '').strip().split())
    if len(normalized) <= _MAX_COMMAND_PREVIEW_LENGTH:
        return normalized
    return f'{normalized[:_TRUNCATED_COMMAND_PREVIEW_LENGTH]}...'
