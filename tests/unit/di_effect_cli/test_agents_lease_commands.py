"""Tests core lease command mutations and observation acknowledgements."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List
from typing import Optional

import di_effect_cli.agents.commands.lease.leases as leases_cmd
from di_effect_contracts.repo.events.lease import LEASE_ACQUIRE_EVENT_TYPE
from di_effect_contracts.repo.events.lease import LEASE_RELEASE_EVENT_TYPE
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests.unit.di_effect_cli._control_plane import make_agents_paths
from tests.unit.di_effect_cli._control_plane import make_control_plane_snapshot
from tests.unit.di_effect_cli._control_plane import patch_checkout_single_writer
from tests.unit.di_effect_cli._lease_support import _ensure_paths_layout
from tests.unit.di_effect_cli._lease_support import _load_execution_record

# ============================================================================
# Tests
# ============================================================================


def _ready_task(
    *,
    task_id: str = 'task-1',
    task_branch: str = 'task/task-1',
    files: Optional[List[str]] = None,
    **overrides,
):
    payload = {
        'id': task_id,
        'task_branch': task_branch,
        'depends_on_task_ids': [],
        'files': list(files or ['packages/demo.py']),
        'transitions': [
            {
                'owner_surfaces': ['packages/**'],
                'proof_set_ids': ['tests.unit.di_effect_cli.test_agents_lease_commands'],
            }
        ],
    }
    payload.update(overrides)
    return payload


def test_lease_commands(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    recorded = []
    git_status_cwds = []
    session_roots = []
    monkeypatch.setattr(
        leases_cmd,
        'checkout_single_writer_error',
        lambda root=None: session_roots.append(root) or '',
    )
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={'task-1': _ready_task()},
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'coordination_task_ids': ['task-1'],
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )

    lease_path = paths.leases_dir / 'task-1.lock'
    write_json_mapping_file(
        lease_path,
        {'task_id': 'task-1', 'agent': 'agent-x', 'ttl_minutes': 1},
        indent=None,
    )
    assert leases_cmd.acquire_task_lease('task-1', 'agent-1', 1, False) == 1

    lease_path.unlink()
    assert leases_cmd.acquire_task_lease('task-1', 'agent-1', 1, False) == 0
    lease = load_json_mapping_file(lease_path)
    assert lease['execution_id']
    assert lease['execution_disposition'] == 'active'
    assert lease['checkout_root'] == paths.root.as_posix()
    assert lease['checkout_branch'] == 'task/task-1'
    assert lease['checkout_kind'] == 'linked'
    assert lease['primary_root'] == paths.root.as_posix()
    assert lease['primary_expected_branch'] == 'dev'
    assert 'worktree_root' not in lease
    assert 'branch' not in lease
    assert 'checkout_role' not in lease
    assert 'expected_primary_branch' not in lease
    execution = _load_execution_record(paths, 'task-1')
    assert execution['execution_id'] == lease['execution_id']
    assert execution['disposition'] == 'active'
    assert execution['transition_capsule']['subject_kind'] == 'task'
    assert execution['transition_capsule']['subject_id'] == 'task-1'
    assert execution['transition_capsule']['execution_disposition'] == 'active'
    assert recorded[-1]['type'] == LEASE_ACQUIRE_EVENT_TYPE
    assert recorded[-1]['checkout_root'] == paths.root.as_posix()
    assert recorded[-1]['checkout_branch'] == 'task/task-1'
    assert recorded[-1]['checkout_kind'] == 'linked'
    assert recorded[-1]['primary_root'] == paths.root.as_posix()
    assert recorded[-1]['primary_expected_branch'] == 'dev'
    assert 'worktree_root' not in recorded[-1]
    assert 'branch' not in recorded[-1]
    assert 'checkout_role' not in recorded[-1]
    assert 'expected_primary_branch' not in recorded[-1]
    assert recorded[-1]['transition_capsule']['subject_kind'] == 'task'
    assert recorded[-1]['transition_capsule']['subject_id'] == 'task-1'
    assert recorded[-1]['transition_capsule']['execution_disposition'] == 'active'

    assert leases_cmd.release_task_lease('task-1', 'agent-1', 'done') == 0
    execution = _load_execution_record(paths, 'task-1')
    assert execution['disposition'] == 'sealed'
    assert execution['transition_capsule']['execution_disposition'] == 'sealed'
    assert recorded[-1]['type'] == LEASE_RELEASE_EVENT_TYPE
    assert recorded[-1]['transition_capsule']['subject_kind'] == 'task'
    assert recorded[-1]['transition_capsule']['subject_id'] == 'task-1'
    assert recorded[-1]['transition_capsule']['execution_disposition'] == 'sealed'

    monkeypatch.setattr(leases_cmd, 'task_exists', lambda _task: True)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        leases_cmd,
        'git_status_files',
        lambda cwd=None: git_status_cwds.append(cwd) or ['a.py'],
    )
    args = SimpleNamespace(
        task_id='task-1', ttl_minutes=5, force=False, agent='agent-1', sync_files=True
    )
    assert leases_cmd.run_lease_acquire(args) == 0

    args = SimpleNamespace(task_id='task-1', status='next', agent='agent-1')
    assert leases_cmd.run_lease_release(args) == 0

    args = SimpleNamespace(
        task_id=None,
        message='note',
        agent='agent-1',
        kind='context',
        related_task=['task-2'],
        ref=['docs/spec.md'],
    )
    assert leases_cmd.run_note(args) == 0
    assert git_status_cwds == [paths.root]
    assert session_roots
    assert set(session_roots) == {paths.root}


def test_acquire_task_lease_applies_active_directive_patch(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    recorded = []
    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(
        leases_cmd,
        'sync_active_directive',
        lambda *, paths=paths: {
            'directive_id': 'repo.command_plane_convergence',
            'revision': 1,
            'governed_path_prefixes': ['scripts/'],
            'task_kernel_defaults': {
                'recommended_lane': 'kernel',
                'compaction_required': True,
                'subject_ids': ['repo.command_plane'],
                'transition_reuse_decisions': ['extract'],
            },
            'task_kernel_required': {
                'compaction_required': True,
                'subject_ids': ['repo.command_plane'],
                'transition_reuse_decisions': ['extract'],
            },
        },
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={
                'task-1': _ready_task(files=['scripts/demo.py']),
            },
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )

    assert leases_cmd.acquire_task_lease('task-1', 'agent-1', 1, False) == 0

    assert recorded[0]['type'] == 'task.update'
    assert recorded[0]['recommended_lane'] == 'kernel'
    assert recorded[0]['compaction_required'] is True
    assert recorded[0]['subject_ids'] == ['repo.command_plane']
    assert recorded[1]['type'] == LEASE_ACQUIRE_EVENT_TYPE


def test_acquire_task_lease_records_force_override_reasons_in_event(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    recorded = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(leases_cmd, 'sync_active_directive', lambda *, paths=paths: {})
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={'task-1': _ready_task()},
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )

    assert (
        leases_cmd.acquire_task_lease(
            'task-1',
            'agent-1',
            1,
            True,
            paths=paths,
            force_override_reasons=['closeout-debt-override'],
            force_note='Reclaim the active closeout lane before opening anything else.',
        )
        == 0
    )

    lease = load_json_mapping_file(paths.leases_dir / 'task-1.lock')
    assert lease['forced'] is True
    assert lease['force_override_reasons'] == ['closeout-debt-override']
    assert lease['force_note'] == 'Reclaim the active closeout lane before opening anything else.'
    assert recorded[-1]['type'] == LEASE_ACQUIRE_EVENT_TYPE
    assert recorded[-1]['forced'] is True
    assert recorded[-1]['force_override_reasons'] == ['closeout-debt-override']
    assert (
        recorded[-1]['force_note']
        == 'Reclaim the active closeout lane before opening anything else.'
    )


def test_acquire_task_lease_rejects_force_without_force_note(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    errors = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(leases_cmd, 'sync_active_directive', lambda *, paths=paths: {})
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={'task-1': _ready_task()},
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'fail',
        lambda message, code=1: errors.append(message) or code,
    )

    assert leases_cmd.acquire_task_lease('task-1', 'agent-1', 1, True, paths=paths) == 1
    assert errors == [
        'Force override requires --force-note explaining why this break-glass takeover is necessary now.'
    ]
    assert not (paths.leases_dir / 'task-1.lock').exists()


def test_acquire_task_lease_rejects_missing_start_contract(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    errors = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(leases_cmd, 'sync_active_directive', lambda *, paths=paths: {})
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(leases_cmd, 'append_event', lambda event, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'task_branch': 'task/task-1',
                    'depends_on_task_ids': [],
                    'files': ['packages/demo.py'],
                }
            },
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'fail',
        lambda message, code=1: errors.append(message) or code,
    )

    assert leases_cmd.acquire_task_lease('task-1', 'agent-1', 1, False, paths=paths) == 1
    assert errors == [
        'Task task-1 cannot be leased until its start contract is complete: owner_surface, proof_closure. '
        'Fill the missing start-contract fields before opening new scope.'
    ]
    assert not (paths.leases_dir / 'task-1.lock').exists()


def test_acquire_task_lease_rejects_owner_surface_live_wip(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    errors = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(leases_cmd, 'sync_active_directive', lambda *, paths=paths: {})
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(leases_cmd, 'append_event', lambda event, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={
                'task-1': _ready_task(),
                'task-2': _ready_task(
                    task_id='task-2',
                    task_branch='task/task-2',
                    status='now',
                    files=['packages/demo_live.py'],
                ),
            },
            leases={
                'task-2': {
                    'task_id': 'task-2',
                    'agent': 'agent-2',
                    'stale': False,
                    'checkout_root': '/tmp/other-checkout',
                }
            },
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'fail',
        lambda message, code=1: errors.append(message) or code,
    )

    assert leases_cmd.acquire_task_lease('task-1', 'agent-1', 1, False, paths=paths) == 1
    assert errors == [
        'Task task-1 cannot open new scope on owner surface packages/** while live unreplayed '
        'tasks remain: task-2. Close or replay the live slice first. Use --force to override.'
    ]
    assert not (paths.leases_dir / 'task-1.lock').exists()


def test_acquire_task_lease_force_records_owner_surface_wip_override(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    recorded = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(leases_cmd, 'sync_active_directive', lambda *, paths=paths: {})
    monkeypatch.setattr(leases_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        leases_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={
                'task-1': _ready_task(),
                'task-2': _ready_task(
                    task_id='task-2',
                    task_branch='task/task-2',
                    status='now',
                    files=['packages/demo_live.py'],
                ),
            },
            leases={
                'task-2': {
                    'task_id': 'task-2',
                    'agent': 'agent-2',
                    'stale': False,
                    'checkout_root': '/tmp/other-checkout',
                }
            },
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )

    assert (
        leases_cmd.acquire_task_lease(
            'task-1',
            'agent-1',
            1,
            True,
            paths=paths,
            force_note='Resume the live owner lane before expanding scope.',
        )
        == 0
    )

    lease = load_json_mapping_file(paths.leases_dir / 'task-1.lock')
    assert lease['forced'] is True
    assert 'owner-surface-wip-override' in lease['force_override_reasons']
    assert lease['force_note'] == 'Resume the live owner lane before expanding scope.'
    assert recorded[-1]['type'] == LEASE_ACQUIRE_EVENT_TYPE
    assert 'owner-surface-wip-override' in recorded[-1]['force_override_reasons']


def test_run_lease_acquire_rejects_force_without_force_note(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    errors = []

    monkeypatch.setattr(leases_cmd, '_shared_paths_or_exit', lambda: (paths, None))
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={'task-1': _ready_task()},
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'fail',
        lambda message, code=1: errors.append(message) or code,
    )

    args = SimpleNamespace(
        task_id='task-1',
        ttl_minutes=5,
        force=True,
        agent='agent-1',
        sync_files=False,
    )

    assert leases_cmd.run_lease_acquire(args) == 1
    assert errors == [
        'Force override requires --force-note explaining why this break-glass takeover is necessary now.'
    ]


def test_acquire_task_lease_acknowledges_latest_observation_after_write(
    monkeypatch,
    tmp_path,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    events = []
    ack_calls = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        leases_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(leases_cmd, 'sync_active_directive', lambda *, paths=paths: {})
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
        'append_event',
        lambda event, **kwargs: events.append(
            {
                **event,
                'event_id': 'evt-{0}'.format(len(events) + 1),
                'ts': '2026-04-21T10:0{0}:00Z'.format(len(events) + 1),
            }
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            events=list(events),
            tasks={'task-1': _ready_task()},
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='task/task-1',
            current_checkout_kind='linked',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root,
        ),
    )

    assert leases_cmd.acquire_task_lease('task-1', 'agent-1', 5, False) == 0
    assert ack_calls[-1]['agent_id'] == 'agent-1'
    assert ack_calls[-1]['coordination_task_ids'] == ['task-1']
    assert ack_calls[-1]['snapshot'].events[-1]['type'] == LEASE_ACQUIRE_EVENT_TYPE
    assert ack_calls[-1]['snapshot'].events[-1]['event_id'] == 'evt-1'


def test_release_task_lease_acknowledges_latest_observation_after_write(
    monkeypatch,
    tmp_path,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    write_json_mapping_file(
        paths.leases_dir / 'task-1.lock',
        {'task_id': 'task-1', 'agent': 'agent-1', 'ttl_minutes': 5},
        indent=None,
    )
    events = []
    ack_calls = []

    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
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
        'append_event',
        lambda event, **kwargs: events.append(
            {
                **event,
                'event_id': 'evt-{0}'.format(len(events) + 1),
                'ts': '2026-04-21T10:1{0}:00Z'.format(len(events) + 1),
            }
        ),
    )
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            events=list(events),
            tasks={'task-1': {'id': 'task-1', 'status': 'now'}},
        ),
    )

    assert leases_cmd.release_task_lease('task-1', 'agent-1', 'done') == 0
    assert ack_calls[-1]['agent_id'] == 'agent-1'
    assert ack_calls[-1]['coordination_task_ids'] == ['task-1']
    assert ack_calls[-1]['snapshot'].events[-1]['type'] == LEASE_RELEASE_EVENT_TYPE
    assert ack_calls[-1]['snapshot'].events[-1]['event_id'] == 'evt-1'


def test_lease_sync_no_git_status_files_human(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)
    patch_checkout_single_writer(monkeypatch, leases_cmd)
    monkeypatch.setattr(leases_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(leases_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(leases_cmd, 'task_exists', lambda _task: True)
    monkeypatch.setattr(
        leases_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={'task-1': _ready_task()},
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'coordination_task_ids': ['task-1'],
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(leases_cmd, 'acquire_task_lease', lambda *args, **kwargs: 0)
    monkeypatch.setattr(leases_cmd, 'git_status_files', lambda cwd=None: [])

    args = SimpleNamespace(
        task_id='task-1',
        ttl_minutes=5,
        force=False,
        agent='agent-1',
        sync_files=True,
        bootstrap_worktree=False,
    )
    assert leases_cmd.run_lease_acquire(args) == 0
    out = capsys.readouterr().out
    assert 'Lease Acquired' in out
    assert 'task-1' in out
    assert 'No git status files found for sync.' in out
