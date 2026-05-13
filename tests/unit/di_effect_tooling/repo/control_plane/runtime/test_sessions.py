"""Tests for local agent-session discovery and shared-checkout conflict reporting."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.control_plane.runtime.sessions as module

# ============================================================================
# Tests
# ============================================================================


def test_list_active_agent_sessions_classifies_current_active_and_stale(
    tmp_path: Path,
) -> None:
    root = tmp_path / 'repo'
    other = tmp_path / 'other'
    stale = tmp_path / 'removed'
    root.mkdir()
    other.mkdir()
    cwd_by_pid = {101: root, 102: other, 103: stale}

    sessions = module.list_active_agent_sessions(
        process_snapshot=[
            (101, 'codex-aarch64-apple-darwin app-server'),
            (102, 'di-effect control-plane watch'),
            (103, 'di-effect control-plane autopilot'),
            (104, 'ordinary process'),
        ],
        cwd_resolver=cwd_by_pid.get,
        current_ancestor_pids=[101],
    )

    roles = {session.pid: session.role for session in sessions}
    assert roles == {101: 'current', 102: 'active', 103: 'stale'}


def test_shared_checkout_conflict_ignores_current_session(
    tmp_path: Path,
) -> None:
    root = tmp_path / 'repo'
    root.mkdir()

    message = module.describe_shared_checkout_session_conflict(
        root,
        process_snapshot=[(101, 'codex-aarch64-apple-darwin app-server')],
        cwd_resolver={101: root}.get,
        current_ancestor_pids=[101],
    )

    assert message == ''


def test_shared_checkout_conflict_reports_other_active_without_kill_instruction(
    tmp_path: Path,
) -> None:
    root = tmp_path / 'repo'
    root.mkdir()

    message = module.describe_shared_checkout_session_conflict(
        root,
        process_snapshot=[
            (101, 'codex-aarch64-apple-darwin app-server'),
            (102, 'di-effect control-plane watch'),
        ],
        cwd_resolver={101: root, 102: root}.get,
        current_ancestor_pids=[101],
    )

    assert 'other active agent sessions' in message
    assert 'pid=102 role=active' in message
    assert 'Close or move other active sessions into separate linked task worktrees' in message
    assert 'explicit operator action outside this read-only check' in message
    assert 'kill' not in message.lower()
