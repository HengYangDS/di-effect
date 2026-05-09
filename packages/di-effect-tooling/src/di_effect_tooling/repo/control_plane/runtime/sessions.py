"""Local agent-session discovery for shared worktree protection.

Responsibility: detect concurrent agent app-server sessions anchored to one checkout root.
Usage: import from worktree governance checks or agent coordination guardrails.
Boundary: local process inspection only; no control-plane mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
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


def list_active_agent_sessions(
    *,
    process_snapshot: Optional[_ProcessSnapshot] = None,
    cwd_resolver: Optional[_CwdResolver] = None,
) -> List[ActiveAgentSession]:
    """Return active local agent sessions discoverable from the host process table."""
    snapshot = process_snapshot if process_snapshot is not None else list_process_snapshot()
    resolve_cwd = cwd_resolver if cwd_resolver is not None else resolve_process_cwd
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
            )
        )
    sessions.sort(key=lambda item: (item.checkout_root.as_posix(), item.pid, item.command))
    return sessions


def shared_checkout_session_conflicts(
    checkout_root: Path,
    *,
    process_snapshot: Optional[_ProcessSnapshot] = None,
    cwd_resolver: Optional[_CwdResolver] = None,
) -> List[ActiveAgentSession]:
    """Return active agent sessions that currently share the requested checkout root."""
    root = _normalize_path(checkout_root)
    return [
        session
        for session in list_active_agent_sessions(
            process_snapshot=process_snapshot,
            cwd_resolver=cwd_resolver,
        )
        if _same_checkout_root(root, session.checkout_root)
    ]


def describe_shared_checkout_session_conflict(
    checkout_root: Path,
    *,
    process_snapshot: Optional[_ProcessSnapshot] = None,
    cwd_resolver: Optional[_CwdResolver] = None,
) -> str:
    """Return a human-facing error when multiple agent sessions share one checkout."""
    sessions = shared_checkout_session_conflicts(
        checkout_root,
        process_snapshot=process_snapshot,
        cwd_resolver=cwd_resolver,
    )
    if len(sessions) <= 1:
        return ''
    preview = ', '.join(
        [f'pid={session.pid} {_command_preview(session.command)}' for session in sessions]
    )
    return (
        f'Checkout {_normalize_path(checkout_root).as_posix()} has concurrent agent sessions: {preview}. Keep one active agent session per '
        'worktree or move concurrent work into separate linked task worktrees.'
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


def _normalize_path(path: Path) -> Path:
    try:
        return Path(path).resolve()
    except OSError:
        return Path(path).absolute()


def _same_checkout_root(left: Path, right: Path) -> bool:
    return _normalize_path(left) == _normalize_path(right)


def _command_preview(command: str) -> str:
    normalized = ' '.join(str(command or '').strip().split())
    if len(normalized) <= _MAX_COMMAND_PREVIEW_LENGTH:
        return normalized
    return f'{normalized[:_TRUNCATED_COMMAND_PREVIEW_LENGTH]}...'
