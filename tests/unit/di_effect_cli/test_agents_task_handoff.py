"""Tests for di_effect_cli.agents task handoff commands."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import di_effect_cli.agents.commands.tasking.handoffs as handoffs_cmd
from tests._json import load_json_mapping_file
from tests.unit.di_effect_cli._control_plane import make_agents_paths
from tests.unit.di_effect_cli._control_plane import make_control_plane_snapshot
from tests.unit.di_effect_cli._control_plane import patch_checkout_single_writer
from tests.unit.di_effect_cli._lease_support import _ensure_paths_layout
from tests.unit.di_effect_cli._lease_support import _load_execution_record

# ============================================================================
# Tests
# ============================================================================


def test_task_handoff_command(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    recorded = []
    ack_calls = []
    patch_checkout_single_writer(monkeypatch, handoffs_cmd)
    monkeypatch.setattr(handoffs_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        handoffs_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'handoff_markdown_path',
        lambda task_id, *, handoffs_dir=None: (
            (handoffs_dir or paths.handoffs_dir) / '{0}.md'.format(task_id)
        ),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'handoff_json_path',
        lambda task_id, *, handoffs_dir=None: (
            (handoffs_dir or paths.handoffs_dir) / '{0}.json'.format(task_id)
        ),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'path_ref',
        lambda path, root=None: path.relative_to(root or paths.root).as_posix(),
    )
    monkeypatch.setattr(handoffs_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        handoffs_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'ack_agent_observation',
        lambda agent_id, snapshot, **kwargs: ack_calls.append(
            {'agent_id': agent_id, 'snapshot': snapshot, **kwargs}
        ),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': 'core',
                    'task_branch': 'task/task-1',
                    'files': [
                        'packages/di-effect-cli/src/di_effect_cli/agents/commands/tasking/handoffs.py'
                    ],
                    'transitions': [
                        {
                            'id': 'transition.commit.repo.kernel',
                            'stage': 'commit',
                            'owner_surfaces': ['packages/di-effect-cli/**'],
                            'proof_set_ids': ['tests.unit.di_effect_cli.test_agents_task_handoff'],
                        }
                    ],
                }
            },
            leases={
                'task-1': {
                    'task_id': 'task-1',
                    'agent': 'agent-1',
                    'task_branch': 'task/task-1',
                    'checkout_root': paths.root.as_posix(),
                    'checkout_branch': 'task/task-1',
                    'checkout_kind': 'linked',
                    'primary_root': (paths.root.parent / 'primary').as_posix(),
                    'primary_expected_branch': 'dev',
                    'expected_checkout_root': (paths.root.parent / 'task-task-1').as_posix(),
                }
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'observed_ts': '2026-04-21T10:00:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(handoffs_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        last_step='Implemented branch binding.',
        next_action='Run targeted gates.',
        blocker=['None'],
        evidence_ref=['var/evidence/demo/report.txt'],
        spec_ref=['openspec/changes/enforce-primary-worktree-dev/proposal.md'],
        rollback_hint='Re-acquire the lease before resuming.',
        force=False,
        quiet=True,
        agent='agent-1',
    )
    assert handoffs_cmd.run_task_handoff(args) == 0
    assert (paths.handoffs_dir / 'task-1.md').is_file()
    assert (paths.handoffs_dir / 'task-1.json').is_file()
    assert recorded
    assert recorded[0]['type'] == 'task.handoff'
    assert recorded[0]['execution_id']
    assert recorded[0]['execution_disposition'] == 'handoff'
    assert 'handoff_next_action' not in recorded[0]
    assert 'handoff_updated' not in recorded[0]
    assert recorded[0]['transition_capsule']['subject_kind'] == 'task'
    assert recorded[0]['transition_capsule']['subject_id'] == 'task-1'
    payload = load_json_mapping_file(paths.handoffs_dir / 'task-1.json')
    assert payload['execution_id'] == recorded[0]['execution_id']
    assert payload['primary_expected_branch'] == 'dev'
    assert payload['transition_capsule']['subject_kind'] == 'task'
    assert payload['transition_capsule']['subject_id'] == 'task-1'
    assert payload['transition_capsule']['execution_id'] == recorded[0]['execution_id']
    assert payload['transition_capsule']['recovery_commands'] == ['Run targeted gates.']
    assert payload['transition_capsule']['owner_surface'] == 'packages/di-effect-cli/**'
    assert (
        payload['transition_capsule']['proof_closure']
        == 'tests.unit.di_effect_cli.test_agents_task_handoff'
    )
    assert payload['transition_capsule']['integration_destination'] == 'dev'
    assert payload['transition_capsule']['projection_policy'] == 'source-before-projection'
    assert payload['transition_capsule']['rollback_boundary'] == 'branch:task/task-1'
    assert payload['transition_capsule']['file_manifest'] == [
        'packages/di-effect-cli/src/di_effect_cli/agents/commands/tasking/handoffs.py'
    ]
    assert payload['transition_capsule']['proof_commands'] == ['Run targeted gates.']
    assert payload['transition_capsule']['closeout_commands'] == [
        'di-effect repo task-branch closeout task/task-1 [--delete]'
    ]
    execution = _load_execution_record(paths, 'task-1')
    assert execution['execution_id'] == recorded[0]['execution_id']
    assert execution['disposition'] == 'handoff'
    assert execution['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert execution['transition_capsule']['subject_kind'] == 'task'
    assert execution['transition_capsule']['subject_id'] == 'task-1'
    assert execution['transition_capsule']['execution_id'] == recorded[0]['execution_id']
    assert execution['transition_capsule']['next_action'] == 'Run targeted gates.'
    assert execution['transition_capsule']['owner_surface'] == 'packages/di-effect-cli/**'
    assert ack_calls[-1]['agent_id'] == 'agent-1'
    assert ack_calls[-1]['coordination_task_ids'] == ['task-1']


def test_task_handoff_build_defaults_kernel_convergence_close_first_proof_lane():
    args = SimpleNamespace(
        last_step='Aligned closeout truth.',
        next_action='Close the proof pack.',
        blocker=[],
        evidence_ref=[],
        spec_ref=['openspec/changes/kernel-convergence/proposal.md'],
        recovery_command=[],
        proof_command=[],
        closeout_command=[],
        owner_surface='',
        proof_closure='',
        integration_destination='',
        projection_policy='',
        rollback_boundary='',
        file_manifest=[],
        rollback_hint='',
    )
    task = {
        'id': 'kernel-convergence',
        'title': 'Kernel convergence close-first',
        'status': 'now',
        'scope': 'core',
        'task_branch': 'task/kernel-convergence',
        'files': ['packages/di-effect-cli/src/di_effect_cli/agents/state/analysis/closeout_plan.py'],
        'transitions': [
            {
                'owner_surfaces': ['packages/di-effect-cli/**'],
                'proof_set_ids': ['tests.unit.di_effect_cli.test_agents_kernel_convergence_drill'],
            }
        ],
    }
    lease = {
        'task_id': 'kernel-convergence',
        'agent': 'agent-1',
        'task_branch': 'task/kernel-convergence',
        'checkout_root': '/repo',
        'checkout_branch': 'task/kernel-convergence',
        'checkout_kind': 'linked',
        'primary_root': '/repo-primary',
        'primary_expected_branch': 'dev',
        'expected_checkout_root': '/repo-kc',
    }
    execution = {'execution_id': 'exec-1', 'disposition': 'handoff'}

    payload = handoffs_cmd.build_handoff_payload(
        args,
        agent_id='agent-1',
        task=task,
        lease=lease,
        execution=execution,
    )

    assert payload['transition_capsule']['owner_surface'] == 'packages/di-effect-cli/**'
    assert (
        payload['transition_capsule']['proof_closure']
        == 'tests.unit.di_effect_cli.test_agents_kernel_convergence_drill'
    )
    assert payload['transition_capsule']['recovery_commands'] == [
        'di-effect test run --kernel-convergence-close-first'
    ]
    assert payload['transition_capsule']['proof_commands'] == [
        'di-effect test run --kernel-convergence-close-first'
    ]
    assert payload['transition_capsule']['closeout_commands'] == [
        'di-effect repo task-branch closeout task/kernel-convergence [--delete]'
    ]


def test_task_handoff_emits_coordination_report_and_acknowledges_agent(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    recorded = []
    ack_calls = []

    patch_checkout_single_writer(monkeypatch, handoffs_cmd)
    monkeypatch.setattr(handoffs_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        handoffs_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'handoff_markdown_path',
        lambda task_id, *, handoffs_dir=None: (
            (handoffs_dir or paths.handoffs_dir) / '{0}.md'.format(task_id)
        ),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'handoff_json_path',
        lambda task_id, *, handoffs_dir=None: (
            (handoffs_dir or paths.handoffs_dir) / '{0}.json'.format(task_id)
        ),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'path_ref',
        lambda path, root=None: path.relative_to(root or paths.root).as_posix(),
    )
    monkeypatch.setattr(handoffs_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        handoffs_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'ack_agent_observation',
        lambda agent_id, snapshot, **kwargs: ack_calls.append(
            {'agent_id': agent_id, 'snapshot': snapshot, **kwargs}
        ),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            events=[
                {
                    'type': 'task.handoff',
                    'event_id': 'evt-5',
                    'ts': '2026-04-21T10:07:00Z',
                    'agent': 'agent-1',
                    'task_id': 'task-1',
                }
            ],
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'next',
                    'scope': 'core',
                    'task_branch': 'task/task-1',
                    'files': [
                        'packages/di-effect-cli/src/di_effect_cli/agents/commands/tasking/handoffs.py'
                    ],
                    'transitions': [
                        {
                            'id': 'transition.commit.repo.kernel',
                            'stage': 'commit',
                            'owner_surfaces': ['packages/di-effect-cli/**'],
                            'proof_set_ids': ['tests.unit.di_effect_cli.test_agents_task_handoff'],
                        }
                    ],
                    'responsible_agent_id': 'agent-1',
                    'handoff_json_ref': 'agents/handoffs/task-1.json',
                    'transition_capsule': {
                        'execution_disposition': 'handoff',
                        'next_action': 'Run cross-agent proof.',
                    },
                }
            },
            leases={
                'task-1': {
                    'task_id': 'task-1',
                    'agent': 'agent-1',
                    'task_branch': 'task/task-1',
                }
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'observed_ts': '2026-04-21T10:07:00Z',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'coordination_task_ids': ['task-1'],
                    'observed_ts': '2026-04-21T10:06:00Z',
                    'age_seconds': 10,
                },
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(handoffs_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        last_step='Finished the shared-kernel split.',
        next_action='Run cross-agent proof.',
        blocker=['None'],
        evidence_ref=['var/evidence/demo/report.txt'],
        spec_ref=['openspec/changes/kernel-convergence/proposal.md'],
        rollback_hint='Re-acquire the lease before resuming.',
        force=False,
        quiet=False,
        agent='agent-1',
    )

    assert handoffs_cmd.run_task_handoff(args) == 0
    out = capsys.readouterr().out
    assert 'Task Handoff Recorded' in out
    assert 'Coordination' in out
    assert 'Coordination Priorities' in out
    assert 'Coordination Edges' in out
    assert 'Handoff JSON:' in out
    assert 'Sync with agent-2' in out
    assert ack_calls[-1]['agent_id'] == 'agent-1'
    assert ack_calls[-1]['coordination_task_ids'] == ['task-1']


def test_task_handoff_rejects_missing_closeout_contract_before_execution_write(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)

    patch_checkout_single_writer(monkeypatch, handoffs_cmd)
    monkeypatch.setattr(handoffs_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        handoffs_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(handoffs_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        handoffs_cmd,
        'record_task_execution_state',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('unexpected execution')),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': 'core',
                    'task_branch': 'task/task-1',
                }
            },
            leases={
                'task-1': {
                    'task_id': 'task-1',
                    'agent': 'agent-1',
                    'task_branch': 'task/task-1',
                    'checkout_root': paths.root.as_posix(),
                    'checkout_branch': 'task/task-1',
                    'checkout_kind': 'linked',
                    'primary_root': (paths.root.parent / 'primary').as_posix(),
                    'primary_expected_branch': 'dev',
                }
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'observed_ts': '2026-04-21T10:00:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(handoffs_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        last_step='Implemented branch binding.',
        next_action='Run targeted gates.',
        blocker=['None'],
        evidence_ref=['var/evidence/demo/report.txt'],
        spec_ref=['openspec/changes/enforce-primary-worktree-dev/proposal.md'],
        rollback_hint='Re-acquire the lease before resuming.',
        force=False,
        quiet=True,
        agent='agent-1',
    )

    assert handoffs_cmd.run_task_handoff(args) == 1
    error_text = capsys.readouterr().err
    assert 'not closeout-ready' in error_text
    assert 'owner_surface' in error_text
    assert 'proof_closure' in error_text
    assert 'file_manifest' in error_text
    assert not (paths.handoffs_dir / 'task-1.md').exists()
    assert not (paths.handoffs_dir / 'task-1.json').exists()


def test_task_handoff_requires_observe_before_lagging_agent_can_record_handoff(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    recorded = []

    patch_checkout_single_writer(monkeypatch, handoffs_cmd)
    monkeypatch.setattr(handoffs_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        handoffs_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(handoffs_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        handoffs_cmd,
        'record_task_execution_state',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('unexpected execution')),
    )
    monkeypatch.setattr(
        handoffs_cmd,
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
                    'message': 'Need kernel resync.',
                }
            ],
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'next',
                    'scope': 'core',
                    'task_branch': 'task/task-1',
                }
            },
            leases={
                'task-1': {
                    'task_id': 'task-1',
                    'agent': 'agent-1',
                    'task_branch': 'task/task-1',
                    'checkout_root': paths.root.as_posix(),
                    'checkout_branch': 'task/task-1',
                    'checkout_kind': 'linked',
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
    monkeypatch.setattr(handoffs_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        last_step='Implemented the task branch binding.',
        next_action='Run targeted proof.',
        blocker=['None'],
        evidence_ref=['var/evidence/demo/report.txt'],
        spec_ref=['openspec/changes/kernel-convergence/proposal.md'],
        rollback_hint='Re-acquire the lease before resuming.',
        force=False,
        quiet=True,
        agent='agent-1',
    )

    assert handoffs_cmd.run_task_handoff(args) == 1
    error_text = capsys.readouterr().err.lower()
    assert 'lagging by 300s with 1 unread coordination update' in error_text
    assert 'di-effect agents observe --task task-1' in error_text
    assert '--force' in error_text
    assert recorded == []
    assert not (paths.handoffs_dir / 'task-1.md').exists()
    assert not (paths.handoffs_dir / 'task-1.json').exists()


def test_task_handoff_requires_pulse_before_missing_heartbeat_agent_can_record_handoff(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    _ensure_paths_layout(paths)
    recorded = []

    patch_checkout_single_writer(monkeypatch, handoffs_cmd)
    monkeypatch.setattr(handoffs_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        handoffs_cmd,
        'ensure_layout',
        lambda *args, **kwargs: _ensure_paths_layout(paths),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'append_event',
        lambda event, **kwargs: recorded.append(event),
    )
    monkeypatch.setattr(handoffs_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        handoffs_cmd,
        'record_task_execution_state',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('unexpected execution')),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=paths: make_control_plane_snapshot(
            paths,
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'next',
                    'scope': 'core',
                    'task_branch': 'task/task-1',
                }
            },
            leases={
                'task-1': {
                    'task_id': 'task-1',
                    'agent': 'agent-1',
                    'task_branch': 'task/task-1',
                    'checkout_root': paths.root.as_posix(),
                    'checkout_branch': 'task/task-1',
                    'checkout_kind': 'linked',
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
    monkeypatch.setattr(handoffs_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        last_step='Implemented the task branch binding.',
        next_action='Run targeted proof.',
        blocker=['None'],
        evidence_ref=['var/evidence/demo/report.txt'],
        spec_ref=['openspec/changes/kernel-convergence/proposal.md'],
        rollback_hint='Re-acquire the lease before resuming.',
        force=False,
        quiet=True,
        agent='agent-1',
    )

    assert handoffs_cmd.run_task_handoff(args) == 1
    error_text = capsys.readouterr().err.lower()
    assert 'missing heartbeat; this agent may be operating on stale memory' in error_text
    assert 'di-effect agents pulse --silent' in error_text
    assert recorded == []
    assert not (paths.handoffs_dir / 'task-1.md').exists()
    assert not (paths.handoffs_dir / 'task-1.json').exists()


def test_task_handoff_blocks_shared_checkout_session_conflict(monkeypatch, tmp_path):
    conflict = 'Checkout conflict: pid=101, pid=202.'
    captured = {}
    paths = make_agents_paths(tmp_path)
    session_roots = []

    def _fake_fail(message, code=1):  # noqa: ANN001
        captured['message'] = message
        captured['code'] = code
        return 23

    monkeypatch.setattr(handoffs_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        handoffs_cmd,
        'checkout_single_writer_error',
        lambda root=None: session_roots.append(root) or conflict,
    )
    monkeypatch.setattr(handoffs_cmd, 'fail', _fake_fail)
    monkeypatch.setattr(
        handoffs_cmd,
        'ensure_layout',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError('unexpected layout')),
    )

    assert handoffs_cmd.run_task_handoff(SimpleNamespace(task_id='task-1')) == 23
    assert captured['message'] == conflict
    assert session_roots == [paths.root]
