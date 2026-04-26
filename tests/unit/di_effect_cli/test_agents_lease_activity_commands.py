"""Tests lease release, note, touch, and session guard flows."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.lease.guardrails as lease_guardrails
import di_effect_cli.agents.commands.lease.leases as leases_cmd
from tests._json import write_json_mapping_file
from tests.unit.di_effect_cli._control_plane import make_agents_paths
from tests.unit.di_effect_cli._control_plane import make_control_plane_snapshot
from tests.unit.di_effect_cli._control_plane import patch_checkout_single_writer
from tests.unit.di_effect_cli._lease_support import _ensure_paths_layout

# ============================================================================
# Tests
# ============================================================================


def test_run_lease_release_emits_coordination_report(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(leases_cmd, 'release_task_lease', lambda *args, **kwargs: 0)
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            events=[
                {
                    'type': 'lease.release',
                    'event_id': 'evt-3',
                    'ts': '2026-04-21T10:03:00Z',
                    'agent': 'agent-1',
                    'task_id': 'task-1',
                    'status': 'next',
                }
            ],
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'status': 'next',
                    'responsible_agent_id': 'agent-1',
                }
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['task-1'],
                    'observed_event_id': 'evt-3',
                    'observed_ts': '2026-04-21T10:03:00Z',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'coordination_task_ids': ['task-1'],
                    'observed_ts': '2026-04-21T10:02:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )

    args = SimpleNamespace(task_id='task-1', status='next', agent='agent-1')
    assert leases_cmd.run_lease_release(args) == 0
    out = capsys.readouterr().out
    assert 'Lease Released' in out
    assert 'Coordination' in out
    assert 'Coordination Priorities' in out
    assert 'Coordination Edges' in out
    assert 'Sync with agent-2' in out


def test_run_note_emits_coordination_report_and_acknowledges_observation(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)
    ack_calls = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(leases_cmd, 'append_event', lambda event, **kwargs: None)
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'ack_agent_observation',
        lambda agent_id, snapshot, **kwargs: ack_calls.append(
            {'agent_id': agent_id, 'snapshot': snapshot, **kwargs}
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-4',
                    'ts': '2026-04-21T10:04:00Z',
                    'agent': 'agent-1',
                    'task_id': 'task-1',
                    'related_task_ids': ['task-2'],
                    'refs': ['docs/spec.md'],
                    'message': 'Need one more proof pass.',
                }
            ],
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'status': 'now',
                    'responsible_agent_id': 'agent-1',
                    'context_refs': ['docs/spec.md'],
                    'subject_ids': ['repo.kernel'],
                },
                'task-2': {
                    'id': 'task-2',
                    'status': 'next',
                    'responsible_agent_id': 'agent-2',
                    'context_refs': ['docs/spec.md'],
                    'subject_ids': ['repo.kernel'],
                },
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['task-1'],
                    'observed_event_id': 'evt-4',
                    'observed_ts': '2026-04-21T10:04:00Z',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'active_task_ids': ['task-2'],
                    'observed_event_id': 'evt-4',
                    'observed_ts': '2026-04-21T10:04:00Z',
                    'age_seconds': 10,
                },
            ],
            derive_awareness=True,
        ),
    )

    args = SimpleNamespace(
        task_id='task-1',
        message='Need one more proof pass.',
        agent='agent-1',
        kind='context',
        related_task=['task-2'],
        ref=['docs/spec.md'],
    )
    assert leases_cmd.run_note(args) == 0
    out = capsys.readouterr().out
    assert 'Note Recorded' in out
    assert 'Coordination' in out
    assert 'Coordination Priorities' in out
    assert 'Coordination Edges' in out
    assert 'Message: Need one more proof pass.' in out
    assert 'Sync with agent-2' in out
    assert 'repo.kernel' in out
    assert ack_calls[-1]['agent_id'] == 'agent-1'
    assert ack_calls[-1]['snapshot'].events[-1]['event_id'] == 'evt-4'
    assert ack_calls[-1]['coordination_task_ids'] == ['task-1', 'task-2']
    assert ack_calls[-1]['extra_context_refs'] == ['docs/spec.md']


def test_run_note_quiet_acknowledges_observation(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    ack_calls = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(leases_cmd, 'append_event', lambda event, **kwargs: None)
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'ack_agent_observation',
        lambda agent_id, snapshot, **kwargs: ack_calls.append(
            {'agent_id': agent_id, 'snapshot': snapshot, **kwargs}
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-4',
                    'ts': '2026-04-21T10:04:00Z',
                    'agent': 'agent-1',
                    'task_id': 'task-1',
                    'related_task_ids': ['task-2'],
                    'refs': ['docs/spec.md'],
                    'message': 'Need one more proof pass.',
                }
            ],
            tasks={
                'task-1': {'id': 'task-1', 'status': 'now'},
                'task-2': {'id': 'task-2', 'status': 'next'},
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['task-1'],
                    'coordination_task_ids': ['task-2'],
                    'observed_event_id': 'evt-4',
                    'observed_ts': '2026-04-21T10:04:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )

    args = SimpleNamespace(
        task_id='task-1',
        message='Need one more proof pass.',
        agent='agent-1',
        kind='context',
        related_task=['task-2'],
        ref=['docs/spec.md'],
        quiet=True,
    )

    assert leases_cmd.run_note(args) == 0
    assert ack_calls[-1]['agent_id'] == 'agent-1'
    assert ack_calls[-1]['snapshot'].events[-1]['event_id'] == 'evt-4'
    assert ack_calls[-1]['coordination_task_ids'] == ['task-1', 'task-2']
    assert ack_calls[-1]['extra_context_refs'] == ['docs/spec.md']


def test_run_note_requires_observe_before_lagging_agent_can_record_note(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    appended = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        leases_cmd,
        'append_event',
        lambda event, **kwargs: appended.append(event),
    )
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-1',
                    'ts': '2026-04-21T10:05:00Z',
                    'agent': 'agent-2',
                    'task_id': 'task-1',
                    'message': 'Need one more proof pass.',
                }
            ],
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'status': 'now',
                    'context_refs': ['docs/spec.md'],
                }
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['task-1'],
                    'observed_ts': '2026-04-21T10:00:00Z',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'coordination_task_ids': ['task-1'],
                    'observed_event_id': 'evt-1',
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                },
            ],
            derive_awareness=True,
        ),
    )

    args = SimpleNamespace(
        task_id='task-1',
        message='Need one more proof pass.',
        agent='agent-1',
        kind='context',
        related_task=[],
        ref=['docs/spec.md'],
    )

    assert leases_cmd.run_note(args) == 1
    error_text = capsys.readouterr().err.lower()
    assert 'lagging by 300s with 1 unread coordination update' in error_text
    assert 'di-effect agents observe --task task-1 --ref docs/spec.md' in error_text
    assert '--force' not in error_text
    assert appended == []


def test_run_note_requires_pulse_before_missing_heartbeat_agent_can_record_note(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    appended = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        leases_cmd,
        'append_event',
        lambda event, **kwargs: appended.append(event),
    )
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'status': 'now',
                    'context_refs': ['docs/spec.md'],
                    'responsible_agent_id': 'agent-1',
                }
            },
            awareness={
                'summary': {'tracked_agents': 1},
                'agents': {
                    'agent-1': {
                        'agent_id': 'agent-1',
                        'heartbeat_present': False,
                        'stale': False,
                        'active_task_ids': [],
                        'coordination_task_ids': ['task-1'],
                        'observed_event_id': '',
                        'observed_ts': '',
                        'unread_count': 0,
                        'sync_targets': [],
                        'inbox': [],
                    }
                },
                'tasks': {},
                'sync_edges': [],
                'coordination_actions': [],
                'recent_events': [],
                'warnings': [],
            },
        ),
    )

    args = SimpleNamespace(
        task_id='task-1',
        message='Need one more proof pass.',
        agent='agent-1',
        kind='context',
        related_task=[],
        ref=['docs/spec.md'],
    )

    assert leases_cmd.run_note(args) == 1
    error_text = capsys.readouterr().err.lower()
    assert 'missing heartbeat; this agent may be operating on stale memory' in error_text
    assert 'di-effect agents pulse --silent' in error_text
    assert appended == []


def test_run_lease_release_requires_pulse_before_missing_heartbeat_agent_can_release(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    released = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        leases_cmd,
        'release_task_lease',
        lambda *args, **kwargs: released.append((args, kwargs)) or 0,
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'status': 'next',
                    'responsible_agent_id': 'agent-1',
                }
            },
            leases={
                'task-1': {
                    'task_id': 'task-1',
                    'agent': 'agent-1',
                    'stale': False,
                }
            },
            awareness={
                'summary': {'tracked_agents': 1},
                'agents': {
                    'agent-1': {
                        'agent_id': 'agent-1',
                        'heartbeat_present': False,
                        'stale': False,
                        'active_task_ids': ['task-1'],
                        'coordination_task_ids': [],
                        'observed_event_id': '',
                        'observed_ts': '',
                        'unread_count': 0,
                        'sync_targets': [],
                        'inbox': [],
                    }
                },
                'tasks': {},
                'sync_edges': [],
                'coordination_actions': [],
                'recent_events': [],
                'warnings': [],
            },
        ),
    )

    args = SimpleNamespace(task_id='task-1', status='next', agent='agent-1')

    assert leases_cmd.run_lease_release(args) == 1
    error_text = capsys.readouterr().err.lower()
    assert 'missing heartbeat; this agent may be operating on stale memory' in error_text
    assert 'di-effect agents pulse --silent' in error_text
    assert released == []


def test_run_touch_acknowledges_observation(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    lease_path = paths.leases_dir / 'task-1.lock'
    write_json_mapping_file(
        lease_path,
        {'task_id': 'task-1', 'agent': 'agent-1', 'ttl_minutes': 5},
        indent=None,
    )
    touched = []
    recorded = []
    ack_calls = []

    def _record_touch(path, **kwargs):
        touched.append(path)

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(leases_cmd, 'touch_lease_file', _record_touch)
    monkeypatch.setattr(
        leases_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'ack_agent_observation',
        lambda agent_id, snapshot, **kwargs: ack_calls.append(
            {'agent_id': agent_id, 'snapshot': snapshot, **kwargs}
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-2',
                    'ts': '2026-04-21T10:06:00Z',
                    'agent': 'agent-1',
                    'task_id': 'task-1',
                    'message': 'touched lease',
                }
            ],
            tasks={'task-1': {'id': 'task-1'}},
            leases={'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False}},
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['task-1'],
                    'observed_event_id': 'evt-2',
                    'observed_ts': '2026-04-21T10:06:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )

    assert leases_cmd.run_touch(SimpleNamespace(task_id='task-1', agent='agent-1')) == 0
    assert touched == [lease_path]
    assert recorded[-1]['message'] == 'touched lease'
    assert ack_calls[-1]['agent_id'] == 'agent-1'
    assert ack_calls[-1]['coordination_task_ids'] == ['task-1']
    assert ack_calls[-1]['snapshot'].events[-1]['event_id'] == 'evt-2'


def test_run_touch_requires_observe_before_lagging_agent_can_refresh_lease(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    write_json_mapping_file(
        paths.leases_dir / 'task-1.lock',
        {'task_id': 'task-1', 'agent': 'agent-1', 'ttl_minutes': 5},
        indent=None,
    )
    touched = []
    recorded = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        leases_cmd,
        'touch_lease_file',
        lambda path, **kwargs: touched.append(path),
    )
    monkeypatch.setattr(
        leases_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'ack_agent_observation',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('unexpected ack')),
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-1',
                    'ts': '2026-04-21T10:05:00Z',
                    'agent': 'agent-2',
                    'task_id': 'task-1',
                    'message': 'Need one more proof pass.',
                }
            ],
            tasks={'task-1': {'id': 'task-1'}},
            leases={'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False}},
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['task-1'],
                    'observed_ts': '2026-04-21T10:00:00Z',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'coordination_task_ids': ['task-1'],
                    'observed_event_id': 'evt-1',
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                },
            ],
            derive_awareness=True,
        ),
    )

    assert leases_cmd.run_touch(SimpleNamespace(task_id='task-1', agent='agent-1')) == 1
    error_text = capsys.readouterr().err.lower()
    assert 'lagging by 300s with 1 unread coordination update' in error_text
    assert 'di-effect agents observe --task task-1' in error_text
    assert '--force' not in error_text
    assert touched == []
    assert recorded == []


def test_lease_binding_error_blocks_shared_writer_conflict(monkeypatch, tmp_path):
    conflict = 'Checkout conflict: pid=101, pid=202.'
    patch_checkout_single_writer(monkeypatch, lease_guardrails, error=conflict)
    binding = SimpleNamespace(
        current_checkout_kind='linked',
        current_branch='task/task-1',
        task_branch='task/task-1',
        primary_expected_branch='dev',
        primary_root=tmp_path / 'primary',
        current_root=tmp_path,
        expected_task_worktree_path=tmp_path / 'task-task-1',
        primary_matches_expected=True,
    )

    assert lease_guardrails.lease_binding_error('task-1', binding) == conflict


def test_run_lease_mutators_block_shared_checkout_session_conflict(monkeypatch, tmp_path):
    conflict = 'Checkout conflict: pid=101, pid=202.'
    captured = {}
    paths = make_agents_paths(tmp_path)
    session_roots = []

    def _fake_fail(message, code=1):  # noqa: ANN001
        captured['message'] = message
        captured['code'] = code
        return 17

    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        leases_cmd,
        'checkout_single_writer_error',
        lambda root=None: session_roots.append(root) or conflict,
    )
    monkeypatch.setattr(leases_cmd, 'fail', _fake_fail)
    monkeypatch.setattr(
        leases_cmd,
        'refresh_agent_presence',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected presence')),
    )
    monkeypatch.setattr(
        leases_cmd,
        'ack_agent_observation',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected ack')),
    )
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected layout')),
    )
    monkeypatch.setattr(
        leases_cmd,
        'append_event',
        lambda _event, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected event append')),
    )
    monkeypatch.setattr(
        leases_cmd,
        'touch_lease_file',
        lambda _path: (_ for _ in ()).throw(AssertionError('unexpected lease touch')),
    )
    monkeypatch.setattr(
        leases_cmd,
        'get_agent_id',
        lambda _args: (_ for _ in ()).throw(AssertionError('unexpected agent lookup')),
    )

    assert leases_cmd.run_lease_acquire(SimpleNamespace(task_id='task-1')) == 17
    assert captured['message'] == conflict
    assert leases_cmd.run_lease_release(SimpleNamespace(task_id='task-1')) == 17
    assert leases_cmd.run_note(SimpleNamespace(task_id='task-1')) == 17
    assert leases_cmd.run_touch(SimpleNamespace(task_id='task-1')) == 17
    assert session_roots == [paths.root, paths.root, paths.root, paths.root]


def test_lease_mutation_helpers_block_shared_checkout_session_conflict(monkeypatch, tmp_path):
    conflict = 'Checkout conflict: pid=101, pid=202.'
    captured = {}
    paths = make_agents_paths(tmp_path, include_execution_store=True)

    def _fake_fail(message, code=1):  # noqa: ANN001
        captured['message'] = message
        captured['code'] = code
        return 19

    patch_checkout_single_writer(monkeypatch, leases_cmd, error=conflict)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'fail', _fake_fail)
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected layout')),
    )
    monkeypatch.setattr(
        leases_cmd,
        'read_json',
        lambda _path: (_ for _ in ()).throw(AssertionError('unexpected lease read')),
    )
    monkeypatch.setattr(
        leases_cmd,
        'ack_agent_observation',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected ack')),
    )

    assert leases_cmd.acquire_task_lease('task-1', 'agent-1', 5, False) == 19
    assert captured['message'] == conflict
    assert leases_cmd.release_task_lease('task-1', 'agent-1', 'done') == 19
