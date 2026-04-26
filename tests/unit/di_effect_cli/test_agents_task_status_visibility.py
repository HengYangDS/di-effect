"""Tests task status visibility projections and transition capsule selection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.tasking.status as task_status_cmd
import di_effect_cli.agents.state.runtime.observation as observation_mod
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file
from tests.unit.di_effect_cli._control_plane import make_agents_paths
from tests.unit.di_effect_cli._control_plane import make_control_plane_snapshot

# ============================================================================
# Helpers
# ============================================================================


def _unexpected_write(*args, **kwargs):  # noqa: ANN002, ANN003
    raise AssertionError('unexpected write')


# ============================================================================
# Tests
# ============================================================================


def test_task_status_json_uses_explicit_coordination_fields(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        task_status_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': 'core',
                    'priority': 1,
                    'files': ['a.py'],
                    'shared_files': ['a.py'],
                    'shared_file_owner_task_id': 'task-1',
                    'commit_cadence_minutes': 15,
                }
            },
            coordination={
                'warnings': [],
                'tasks': {
                    'task-1': {
                        'owned_shared_files': ['a.py'],
                        'invalid_shared_ownership_files': [],
                    }
                },
                'files': {
                    'a.py': {
                        'status': 'shared-owned',
                        'owner_task_id': 'task-1',
                    }
                },
            },
            projection={'task-1': {'state': 'implementing'}},
            projection_counts={'implementing': 1},
            convergence={
                'summary': {'tracked_peers': 2, 'changed_scope_paths': 3},
                'current_checkout': {
                    'checkout_root': '/tmp/task-worktree',
                    'checkout_branch': 'task/task-1',
                    'checkout_kind': 'linked',
                },
                'repo_local_mcp': {
                    'ai': {'path': '/tmp/task-worktree/.ai/mcp/mcp.json', 'exists': True},
                    'junie': {'path': '/tmp/task-worktree/.junie/mcp/mcp.json', 'exists': True},
                },
                'warnings': [],
            },
            execution_mode={
                'mode': 'local-first-split-authority',
                'mutation_plane': 'control_plane',
                'authority_plane': 'youtrack',
                'provider_status': {'ready': False, 'control_plane_locked': True},
                'warnings': [
                    'Configured authority plane is youtrack, but this CLI writes task state to the local agents runtime rooted at /tmp/agents-runtime.'
                ],
            },
        ),
    )
    monkeypatch.setattr(
        task_status_cmd,
        'load_runtime_directive',
        lambda *, paths=None: {
            'directive_id': 'repo.command_plane_convergence',
            'revision': 1,
            'status': 'active',
            'end_state': {
                'public_entrypoint': 'di-effect',
                'command_registry_path': 'packages/di-effect-cli',
                'projection_only_roots': ['scripts/', 'tests/unit/scripts/'],
                'compatibility_aliases': False,
            },
        },
    )
    args = SimpleNamespace(json=True, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['execution_mode']['authority_plane'] == 'youtrack'
    assert payload['convergence']['summary']['tracked_peers'] == 2
    assert payload['convergence']['summary']['changed_scope_paths'] == 3
    assert payload['convergence']['current_checkout']['checkout_branch'] == 'task/task-1'
    assert payload['convergence']['repo_local_mcp']['ai']['exists'] is True
    assert payload['directive']['end_state']['public_entrypoint'] == 'di-effect'
    assert payload['warnings'] == [
        'Configured authority plane is youtrack, but this CLI writes task state to the local agents runtime rooted at /tmp/agents-runtime.'
    ]
    task_payload = payload['tasks'][0]
    assert task_payload['shared_file_owner_task_id'] == 'task-1'
    assert task_payload['commit_cadence_minutes'] == 15
    assert task_payload['recommended_lane'] == ''
    assert task_payload['kernel_compaction_frontload'] is False
    assert task_payload['compaction_required'] is False
    assert task_payload['transition_reuse_decisions'] == []
    assert task_payload['subject_ids'] == []
    assert task_payload['transition_ids'] == []
    assert task_payload['closeout_ready'] is False
    assert task_payload['closeout_gap_fields'] == []
    assert task_payload['closeout_plan'] == {}
    assert sorted(task_payload) == sorted(
        [
            'lease',
            'closeout_gap_fields',
            'closeout_plan',
            'closeout_ready',
            'compaction_required',
            'commit_cadence_minutes',
            'coordination',
            'context_refs',
            'depends_on_task_ids',
            'files',
            'handoff_json_ref',
            'kernel_compaction_frontload',
            'last_commit_ts',
            'last_push_ts',
            'priority',
            'push_pending',
            'recommended_lane',
            'scope',
            'responsible_agent_id',
            'shared_file_owner_task_id',
            'shared_files',
            'state_projection',
            'status',
            'subject_ids',
            'task_branch',
            'task_id',
            'title',
            'transition_capsule',
            'transition_ids',
            'transition_reuse_decisions',
        ]
    )


def test_task_status_json_emits_awareness_without_writing_heartbeat(monkeypatch, capsys, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(task_status_cmd, 'load_runtime_directive', lambda *, paths=None: {})
    monkeypatch.setattr(
        task_status_cmd, 'summarize_directive_compliance', lambda *args, **kwargs: {}
    )
    monkeypatch.setattr(observation_mod, 'write_agent_heartbeat', _unexpected_write)
    monkeypatch.setattr(
        task_status_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(tmp_path, include_execution_store=True),
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-1',
                    'ts': '2026-04-21T10:00:00Z',
                    'agent': 'agent-2',
                    'task_id': 'task-1',
                    'message': 'Need one more proof pass.',
                },
                {
                    'type': 'task.handoff',
                    'event_id': 'evt-2',
                    'ts': '2026-04-21T10:05:00Z',
                    'agent': 'agent-2',
                    'task_id': 'task-1',
                },
            ],
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'next',
                    'responsible_agent_id': 'agent-1',
                    'context_refs': ['docs/shared.md'],
                    'handoff_json_ref': 'var/tools/agents/handoffs/task-1.json',
                    'transition_capsule': {
                        'execution_disposition': 'handoff',
                        'next_action': 'Run targeted proof.',
                    },
                },
                'task-2': {
                    'id': 'task-2',
                    'title': 'Task 2',
                    'status': 'now',
                    'responsible_agent_id': 'agent-2',
                    'context_refs': ['docs/other.md'],
                },
                'task-3': {
                    'id': 'task-3',
                    'title': 'Task 3',
                    'status': 'next',
                    'responsible_agent_id': 'agent-3',
                    'context_refs': ['docs/shared.md'],
                },
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'active_task_ids': ['task-2'],
                    'coordination_task_ids': ['task-1'],
                    'observed_event_id': 'evt-2',
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-3',
                    'coordination_task_ids': ['task-3'],
                    'observed_event_id': 'evt-3',
                    'observed_ts': '2026-04-21T10:04:00Z',
                    'age_seconds': 130,
                },
            ],
            derive_awareness=True,
        ),
    )

    args = SimpleNamespace(json=True, json_lines=False, agent='agent-1')
    assert task_status_cmd.run_status(args) == 0

    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['awareness']['summary']['pending_handoffs'] == 1
    assert payload['awareness']['summary']['pending_closeout_gaps'] == 1
    assert payload['awareness']['agent_view']['agent_id'] == 'agent-1'
    assert payload['awareness']['agent_view']['heartbeat_present'] is True
    assert payload['awareness']['agent_view']['unread_count'] == 2
    assert payload['awareness']['agent_view']['closeout_gap_task_ids'] == ['task-1']
    assert payload['awareness']['agent_view']['tail_close_task_ids'] == ['task-1']
    assert payload['awareness']['agent_view']['tail_close_plans'][0]['state'] == 'closeout-gap'
    assert payload['awareness']['agent_view']['observation_state'] == 'lagging'
    assert payload['awareness']['agent_view']['observation_lag_seconds'] == 0
    assert (
        (payload['awareness']['agent_view']['observation_summary'])
        == 'lagging with 2 unread coordination updates'
    )
    assert payload['awareness']['agent_view']['sync_targets'][0]['agent_id'] == 'agent-2'
    assert payload['awareness']['agent_view']['sync_targets'][0]['peer_active_task_ids'] == [
        'task-2'
    ]
    assert payload['awareness']['agent_view']['sync_targets'][1]['agent_id'] == 'agent-3'
    assert payload['awareness']['agent_view']['sync_targets'][1]['peer_coordination_task_ids'] == [
        'task-3'
    ]
    assert payload['awareness']['agent_view']['sync_targets'][1]['peer_stale'] is True
    assert (
        'Selected agent agent-1: lagging with 2 unread coordination updates' in payload['warnings']
    )


def test_task_status_json_projects_peer_unread_observation_gaps(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(task_status_cmd, 'load_runtime_directive', lambda *, paths=None: {})
    monkeypatch.setattr(
        task_status_cmd, 'summarize_directive_compliance', lambda *args, **kwargs: {}
    )
    monkeypatch.setattr(
        task_status_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-1',
                    'ts': '2026-04-21T10:09:00Z',
                    'agent': 'agent-b',
                    'task_id': 'task-b',
                    'message': 'Kernel protocol changed; resync the branch contract.',
                }
            ],
            tasks={
                'task-b': {
                    'id': 'task-b',
                    'title': 'Task B',
                    'status': 'now',
                    'responsible_agent_id': 'agent-b',
                    'subject_ids': ['repo.kernel'],
                }
            },
            heartbeats=[
                {
                    'agent_id': 'agent-a',
                    'coordination_subject_ids': ['repo.kernel'],
                    'observed_ts': '2026-04-21T10:00:00Z',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-b',
                    'active_task_ids': ['task-b'],
                    'observed_event_id': 'evt-1',
                    'observed_ts': '2026-04-21T10:09:00Z',
                    'age_seconds': 10,
                },
            ],
            derive_awareness=True,
        ),
    )

    args = SimpleNamespace(json=True, json_lines=False, agent='agent-b')
    assert task_status_cmd.run_status(args) == 0

    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['awareness']['summary']['pending_observation_gaps'] == 1
    assert payload['awareness']['summary']['stalled_observation_gaps'] == 0
    assert payload['awareness']['agent_view']['agent_id'] == 'agent-b'
    assert payload['awareness']['agent_view']['heartbeat_present'] is True
    assert payload['awareness']['agent_view']['observation_state'] == 'current'
    assert payload['awareness']['agent_view']['observation_lag_seconds'] == 0
    assert payload['awareness']['sync_edges'] == [
        {
            'agent_ids': ['agent-a', 'agent-b'],
            'task_ids': ['task-b'],
            'reasons': ['subject', 'note'],
            'direction': 'mutual',
            'pending_observation_gaps': 1,
            'pending_observation_agent_ids': ['agent-a'],
            'pending_observation_gap_counts': {'agent-a': 1},
            'observation_gap_state': 'pending',
        }
    ]
    assert payload['awareness']['coordination_actions'] == [
        {
            'agent_ids': ['agent-a', 'agent-b'],
            'task_ids': ['task-b'],
            'reasons': ['subject', 'note'],
            'direction': 'mutual',
            'pending_observation_gaps': 1,
            'pending_observation_agent_ids': ['agent-a'],
            'observation_gap_state': 'pending',
            'kind': 'pending-observation-gap',
            'severity': 'action',
        }
    ]
    sync_target = payload['awareness']['agent_view']['sync_targets'][0]
    assert sync_target['agent_id'] == 'agent-a'
    assert sync_target['task_ids'] == ['task-b']
    assert sync_target['reasons'] == ['subject', 'note']
    assert sync_target['peer_unread_task_ids'] == ['task-b']
    assert sync_target['peer_unread_count'] == 1


def test_task_status_json_surfaces_active_break_glass_leases(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(task_status_cmd, 'load_runtime_directive', lambda *, paths=None: {})
    monkeypatch.setattr(
        task_status_cmd, 'summarize_directive_compliance', lambda *args, **kwargs: {}
    )
    monkeypatch.setattr(
        task_status_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'responsible_agent_id': 'agent-1',
                }
            },
            leases={
                'task-1': {
                    'task_id': 'task-1',
                    'agent': 'agent-1',
                    'stale': False,
                    'ttl_minutes': 15,
                    'task_branch': 'task/task-1',
                    'checkout_root': '/tmp/task-worktree',
                    'checkout_branch': 'task/task-1',
                    'checkout_kind': 'linked',
                    'expected_checkout_root': '/tmp/task-worktree',
                    'forced': True,
                    'force_override_reasons': ['closeout-debt-override'],
                    'force_note': 'Need to finish the forced closeout before new scope.',
                }
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['task-1'],
                    'observed_ts': '2026-04-21T10:10:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )

    args = SimpleNamespace(json=True, json_lines=False, agent='agent-1')
    assert task_status_cmd.run_status(args) == 0

    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['summary']['awareness']['active_break_glass_tasks'] == 1
    assert payload['tasks'][0]['lease']['forced'] is True
    assert payload['tasks'][0]['lease']['force_override_reasons'] == ['closeout-debt-override']
    assert (
        payload['tasks'][0]['lease']['force_note']
        == 'Need to finish the forced closeout before new scope.'
    )
    assert payload['tasks'][0]['closeout_plan']['state'] == 'break-glass-debt'
    assert payload['tasks'][0]['closeout_plan']['break_glass_note'] == (
        'Need to finish the forced closeout before new scope.'
    )
    assert payload['awareness']['agent_view']['break_glass_task_ids'] == ['task-1']
    assert payload['awareness']['agent_view']['tail_close_task_ids'] == ['task-1']
    assert payload['awareness']['agent_view']['tail_close_plans'][0]['state'] == (
        'break-glass-debt'
    )
    assert payload['awareness']['agent_view']['break_glass_overrides'] == [
        {
            'task_id': 'task-1',
            'agent_id': 'agent-1',
            'reasons': ['closeout-debt-override'],
            'force_note': 'Need to finish the forced closeout before new scope.',
        }
    ]


def test_task_status_json_reads_transition_capsule_from_handoff_json(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        paths.handoffs_dir / 'task-1.json',
        {
            'task_id': 'task-1',
            'agent_id': 'agent-1',
            'status': 'now',
            'task_branch': 'task/task-1',
            'execution_id': 'exec-1',
            'execution_disposition': 'handoff',
            'last_step': 'Implemented branch binding.',
            'next_action': 'Run targeted gates.',
            'spec_refs': ['openspec/changes/example/proposal.md'],
            'evidence_refs': ['var/evidence/demo/report.txt'],
            'rollback_hint': 'Re-acquire the lease before resuming.',
        },
        indent=2,
    )
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        task_status_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': 'core',
                    'priority': 1,
                    'task_branch': 'task/task-1',
                    'handoff_json_ref': 'agents/handoffs/task-1.json',
                }
            },
            projection={'task-1': {'state': 'handoff-ready'}},
        ),
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    task_payload = payload['tasks'][0]
    assert task_payload['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert task_payload['closeout_ready'] is False
    assert task_payload['closeout_gap_fields'] == [
        'owner_surface',
        'proof_closure',
        'file_manifest',
    ]
    assert task_payload['closeout_plan']['state'] == 'closeout-gap'
    assert task_payload['closeout_plan']['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert task_payload['closeout_plan']['next_action'] == 'Run targeted gates.'
    assert task_payload['closeout_plan']['proof_commands'] == ['Run targeted gates.']
    assert task_payload['closeout_plan']['closeout_commands'] == [
        'di-effect repo task-branch closeout task/task-1 [--delete]'
    ]
    assert task_payload['transition_capsule']['subject_kind'] == 'task'
    assert task_payload['transition_capsule']['subject_id'] == 'task-1'
    assert task_payload['transition_capsule']['execution_id'] == 'exec-1'
    assert task_payload['transition_capsule']['next_action'] == 'Run targeted gates.'


def test_task_status_json_prefers_state_projected_transition_capsule(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        task_status_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': 'core',
                    'priority': 1,
                    'task_branch': 'task/task-1',
                    'handoff_json_ref': 'agents/handoffs/task-1.json',
                    'transition_capsule': {
                        'subject_kind': 'task',
                        'subject_id': 'task-1',
                        'execution_id': 'exec-1',
                        'next_action': 'Use projected capsule.',
                    },
                }
            },
            projection={'task-1': {'state': 'handoff-ready'}},
        ),
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    task_payload = payload['tasks'][0]
    assert task_payload['transition_capsule']['subject_id'] == 'task-1'
    assert task_payload['transition_capsule']['execution_id'] == 'exec-1'
    assert task_payload['transition_capsule']['next_action'] == 'Use projected capsule.'


def test_task_status_json_prefers_execution_registry_transition_capsule(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        task_status_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': 'core',
                    'priority': 1,
                    'task_branch': 'task/task-1',
                    'handoff_json_ref': '',
                }
            },
            task_executions={
                'task-1': {
                    'task_id': 'task-1',
                    'execution_id': 'exec-1',
                    'disposition': 'handoff',
                    'transition_capsule': {
                        'subject_kind': 'task',
                        'subject_id': 'task-1',
                        'execution_id': 'exec-1',
                        'execution_disposition': 'handoff',
                        'next_action': 'Resume from execution registry.',
                    },
                }
            },
            projection={'task-1': {'state': 'handoff-ready'}},
        ),
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    task_payload = payload['tasks'][0]
    assert task_payload['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert task_payload['transition_capsule']['subject_id'] == 'task-1'
    assert task_payload['transition_capsule']['execution_id'] == 'exec-1'
    assert task_payload['transition_capsule']['next_action'] == 'Resume from execution registry.'


def test_task_status_json_prefers_capsule_mirrors_over_stale_task_handoff_fields(
    monkeypatch,
    capsys,
):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        task_status_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': 'core',
                    'priority': 1,
                    'task_branch': 'task/task-1',
                    'handoff_json_ref': 'agents/handoffs/task-1.json',
                    'handoff_next_action': 'Stale task mirror.',
                    'handoff_updated': '2026-03-01T01:00:00Z',
                }
            },
            task_executions={
                'task-1': {
                    'task_id': 'task-1',
                    'execution_id': 'exec-1',
                    'disposition': 'handoff',
                    'transition_capsule': {
                        'subject_kind': 'task',
                        'subject_id': 'task-1',
                        'execution_id': 'exec-1',
                        'execution_disposition': 'handoff',
                        'updated': '2026-03-01T03:00:00Z',
                        'next_action': 'Use capsule truth.',
                    },
                }
            },
            projection={'task-1': {'state': 'handoff-ready'}},
        ),
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    task_payload = payload['tasks'][0]
    assert task_payload['transition_capsule']['execution_id'] == 'exec-1'
    assert task_payload['transition_capsule']['next_action'] == 'Use capsule truth.'
    assert task_payload['transition_capsule']['updated'] == '2026-03-01T03:00:00Z'
