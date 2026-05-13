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
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_ok
from di_effect_tooling.process.commands.results.access import command_stdout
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
_ProcessSnapshot = Sequence[Tuple[int, str]]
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


def describe_shared_checkout_session_conflict(
    checkout_root: Path,
    *,
    process_snapshot: Optional[_ProcessSnapshot] = None,
    cwd_resolver: Optional[_CwdResolver] = None,
    current_ancestor_pids: Optional[Sequence[int]] = None,
) -> str:
    """Return a human-facing error when multiple agent sessions share one checkout."""
    sessions = shared_checkout_session_conflicts(
        checkout_root,
        process_snapshot=process_snapshot,
        cwd_resolver=cwd_resolver,
        current_ancestor_pids=current_ancestor_pids,
    )
    current_sessions = [session for session in sessions if session.role == 'current']
    other_active = [session for session in sessions if session.role == 'active']
    stale_sessions = [session for session in sessions if session.role == 'stale']
    if not other_active:
        return ''
    current_preview = _session_group_preview(current_sessions) or 'none detected'
    active_preview = _session_group_preview(other_active)
    stale_preview = _session_group_preview(stale_sessions) or 'none detected'
    return (
        f'Checkout {_normalize_path(checkout_root).as_posix()} has other active agent sessions: {active_preview}. '
        f'Current session ancestry: {current_preview}. Stale sessions: {stale_preview}. '
        'Close or move other active sessions into separate linked task worktrees. Only clean up stale '
        'processes as an explicit operator action outside this read-only check.'
    )


# ============================================================================
# Private Helpers
# ============================================================================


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


def _command_preview(command: str) -> str:
    normalized = ' '.join(str(command or '').strip().split())
    if len(normalized) <= _MAX_COMMAND_PREVIEW_LENGTH:
        return normalized
    return f'{normalized[:_TRUNCATED_COMMAND_PREVIEW_LENGTH]}...'
