"""Tests for local agent-session discovery and shared-checkout conflict reporting."""

# ============================================================================
# Imports
# ============================================================================

import re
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


def test_shared_checkout_writer_conflict_ignores_current_session_without_lease(
    tmp_path: Path,
) -> None:
    root = tmp_path / 'repo'
    root.mkdir()

    message = module.describe_shared_checkout_writer_conflict(
        root,
        process_snapshot=[(101, 'codex-aarch64-apple-darwin app-server')],
        cwd_resolver={101: root}.get,
        current_ancestor_pids=[101],
    )

    assert message == ''


def test_shared_checkout_writer_conflict_keeps_processes_diagnostic_without_lease(
    tmp_path: Path,
) -> None:
    root = tmp_path / 'repo'
    root.mkdir()

    message = module.describe_shared_checkout_writer_conflict(
        root,
        process_snapshot=[
            (101, 'codex-aarch64-apple-darwin app-server'),
            (102, 'di-effect control-plane watch'),
        ],
        cwd_resolver={101: root, 102: root}.get,
        current_ancestor_pids=[101],
    )
    diagnostics = module.describe_shared_checkout_session_diagnostics(
        root,
        process_snapshot=[
            (101, 'codex-aarch64-apple-darwin app-server'),
            (102, 'di-effect control-plane watch'),
        ],
        cwd_resolver={101: root, 102: root}.get,
        current_ancestor_pids=[101],
    )

    assert message == ''
    assert 'other active sessions: pid=102 role=active' in diagnostics
    assert 'Process presence alone is not writer ownership' in diagnostics
    assert 'kill' not in message.lower()


def test_shared_checkout_writer_conflict_reports_active_lease_without_process_kill(
    tmp_path: Path,
) -> None:
    root = tmp_path / 'repo'
    root.mkdir()

    message = module.describe_shared_checkout_writer_conflict(
        root,
        current_agent_id='agent-a',
        lease_snapshot=[
            {
                'task_id': 'task-a',
                'agent': 'agent-a',
                'checkout_root': root.as_posix(),
                'age_seconds': 5,
                'ttl_minutes': 120,
            },
            {
                'task_id': 'task-b',
                'agent': 'agent-b',
                'checkout_root': root.as_posix(),
                'age_seconds': 6,
                'ttl_minutes': 120,
            },
        ],
        process_snapshot=[
            (101, 'codex-aarch64-apple-darwin app-server'),
            (102, 'di-effect control-plane watch'),
        ],
        cwd_resolver={101: root, 102: root}.get,
        current_ancestor_pids=[101],
    )

    assert 'conflicting active writer leases' in message
    assert 'task=task-a agent=agent-a' in message
    assert 'task=task-b agent=agent-b' in message
    assert 'Peer process diagnostics only' in message
    assert 'This check never terminates processes' in message
    assert re.search(r'\bkill\b', message.lower()) is None


def test_stale_writer_lease_does_not_block_validation(
    tmp_path: Path,
) -> None:
    root = tmp_path / 'repo'
    root.mkdir()

    message = module.describe_shared_checkout_writer_conflict(
        root,
        current_agent_id='agent-a',
        lease_snapshot=[
            {
                'task_id': 'task-b',
                'agent': 'agent-b',
                'checkout_root': root.as_posix(),
                'age_seconds': 9000,
                'ttl_minutes': 120,
            },
        ],
    )
    leases = module.list_checkout_writer_leases(
        root,
        lease_snapshot=[
            {
                'task_id': 'task-b',
                'agent': 'agent-b',
                'checkout_root': root.as_posix(),
                'age_seconds': 9000,
                'ttl_minutes': 120,
            },
        ],
    )

    assert message == ''
    assert [lease.stale for lease in leases] == [True]


def test_single_active_writer_lease_for_current_agent_is_allowed(
    tmp_path: Path,
) -> None:
    root = tmp_path / 'repo'
    root.mkdir()

    message = module.describe_shared_checkout_writer_conflict(
        root,
        current_agent_id='agent-a',
        lease_snapshot=[
            {
                'task_id': 'task-a',
                'agent': 'agent-a',
                'checkout_root': root.as_posix(),
                'age_seconds': 5,
                'ttl_minutes': 120,
            },
        ],
    )

    assert message == ''
