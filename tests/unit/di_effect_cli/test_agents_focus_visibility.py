"""Tests focus and doctor visibility prioritization for coordination debt."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.operations.diagnostics as diagnostics_cmd
from tests._json import parse_json_mapping_text
from tests._json import parse_jsonl_text
from tests._json import write_json_mapping_file
from tests.unit.di_effect_cli._control_plane import make_agents_paths
from tests.unit.di_effect_cli._control_plane import make_control_plane_snapshot

# ============================================================================
# Tests
# ============================================================================


def test_diagnostics_focus_human(monkeypatch, capsys):
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'now',
                    'responsible_agent_id': 'agent-1',
                    'handoff_json_ref': 'agents/handoffs/t1.json',
                    'transition_capsule': {
                        'execution_disposition': 'handoff',
                        'next_action': 'Resume from handoff capsule.',
                    },
                },
                't2': {
                    'id': 't2',
                    'status': 'now',
                    'responsible_agent_id': 'agent-2',
                },
            },
            coordination={
                'warnings': [],
                'tasks': {
                    't1': {
                        'foreign_active_overlap_task_ids': ['t2'],
                    },
                    't2': {
                        'foreign_active_overlap_task_ids': ['t1'],
                    },
                },
                'files': {},
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['t1'],
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'active_task_ids': ['t2'],
                    'coordination_task_ids': ['t1'],
                    'age_seconds': 10,
                },
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        diagnostics_cmd,
        'select_candidate',
        lambda *args, **kwargs: {
            'task_id': 't1',
            'score': 3,
            'reasons': ['r1'],
            'stale': False,
            'overlap': ['a.py', 'b.py', 'c.py', 'd.py'],
        },
    )

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=False,
        json_lines=False,
        explain=True,
        score_config=None,
        lease=False,
        force=False,
        ttl_minutes=5,
        agent='agent-1',
    )
    assert diagnostics_cmd.run_focus(args) == 0
    out = capsys.readouterr().out
    assert 'Recommended' in out
    assert 'Recommended Task' in out
    assert 'Coordination' in out
    assert 'Close Plan' in out
    assert 'Coordination Priorities' in out
    assert 'Coordination Edges' in out
    assert 'Unread updates' in out
    assert 'Recommended task t1 should sync with agent-2' in out
    assert 'Inbox action: Task t1 has a handoff capsule ready' in out
    assert 'Fill the missing handoff closeout contract' in out
    assert 'Reasons' in out
    assert 'r1' in out


def test_diagnostics_focus_human_surfaces_start_contract_gap(monkeypatch, capsys):
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                    'task_branch': 'task/t1',
                    'files': ['packages/t1.py'],
                }
            },
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        diagnostics_cmd,
        'select_candidate',
        lambda *args, **kwargs: {
            'task_id': 't1',
            'score': 3,
            'reasons': ['status next'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        },
    )

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=False,
        json_lines=False,
        explain=False,
        score_config=None,
        lease=False,
        force=False,
        ttl_minutes=5,
        agent='agent-1',
    )

    assert diagnostics_cmd.run_focus(args) == 0
    out = capsys.readouterr().out
    assert 'Start Contract' in out
    assert 'Missing start-contract fields: owner_surface, proof_closure' in out
    assert 'File manifest: packages/t1.py' in out


def test_diagnostics_focus_human_surfaces_owner_wip_gate(monkeypatch, capsys):
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                    'task_branch': 'task/t1',
                    'files': ['packages/demo/t1.py'],
                    'transitions': [
                        {
                            'owner_surfaces': ['packages/demo/**'],
                            'proof_set_ids': ['tests.unit.demo.t1'],
                        }
                    ],
                },
                't2': {
                    'id': 't2',
                    'status': 'now',
                    'task_branch': 'task/t2',
                    'files': ['packages/demo/t2.py'],
                    'transitions': [
                        {
                            'owner_surfaces': ['packages/demo/**'],
                            'proof_set_ids': ['tests.unit.demo.t2'],
                        }
                    ],
                },
            },
            leases={'t2': {'task_id': 't2', 'agent': 'agent-2', 'stale': False}},
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        diagnostics_cmd,
        'select_candidate',
        lambda *args, **kwargs: {
            'task_id': 't1',
            'score': 3,
            'reasons': ['status next'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        },
    )

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=False,
        json_lines=False,
        explain=False,
        score_config=None,
        lease=False,
        force=False,
        ttl_minutes=5,
        agent='agent-1',
    )

    assert diagnostics_cmd.run_focus(args) == 0
    out = capsys.readouterr().out
    assert 'Owner WIP' in out
    assert 'packages/demo/**' in out
    assert 'Live unreplayed tasks already occupy this owner surface: t2' in out
    assert 'Close or replay the live slice before opening new scope.' in out


def test_diagnostics_focus_json_lines_emits_structured_no_candidate(
    monkeypatch,
    capsys,
    tmp_path,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            paths,
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'done',
                }
            },
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(diagnostics_cmd, 'select_candidate', lambda *args, **kwargs: None)

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=False,
        json_lines=True,
        explain=False,
        score_config=None,
        lease=False,
        force=False,
        ttl_minutes=5,
        agent='agent-1',
    )
    assert diagnostics_cmd.run_focus(args) == 1

    rows = parse_jsonl_text(capsys.readouterr().out)
    assert rows[0]['task_id'] == ''
    assert rows[0]['available'] is False
    assert rows[0]['leased'] is False
    assert rows[0]['message'] == 'No eligible tasks found.'
    assert rows[0]['execution_mode']['mode'] == 'local-first-split-authority'
    assert rows[0]['convergence'] == {}
    assert rows[0]['warnings'] == [
        'Selected agent agent-1: missing heartbeat; this agent may be operating on stale memory'
    ]
    assert rows[0]['coordination_actions'] == []
    assert rows[0]['awareness']['agent_view']['agent_id'] == 'agent-1'


def test_diagnostics_focus_json_lines_emits_structured_no_tasks(monkeypatch, capsys, tmp_path):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            paths,
            tasks={},
        ),
    )

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=False,
        json_lines=True,
        explain=False,
        score_config=None,
        lease=False,
        force=False,
        ttl_minutes=5,
        agent='agent-1',
    )
    assert diagnostics_cmd.run_focus(args) == 1

    rows = parse_jsonl_text(capsys.readouterr().out)
    assert rows[0]['available'] is False
    assert rows[0]['message'] == 'No tasks available.'
    assert rows[0]['execution_mode']['mode'] == 'local-first-split-authority'
    assert rows[0]['convergence'] == {}
    assert rows[0]['warnings'] == [
        'Selected agent agent-1: missing heartbeat; this agent may be operating on stale memory'
    ]


def test_diagnostics_focus_json_projects_convergence_and_warnings(monkeypatch, capsys):
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                }
            },
            awareness={
                'summary': {},
                'agents': {
                    'agent-1': {
                        'heartbeat_present': True,
                        'unread_count': 0,
                        'observed_ts': '2026-04-21T10:00:00Z',
                    }
                },
                'warnings': ['awareness warning'],
                'recent_events': [],
                'sync_edges': [],
                'coordination_actions': [],
            },
            convergence={
                'summary': {'tracked_peers': 2, 'active_peers': 1},
                'warnings': ['peer stale'],
            },
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        diagnostics_cmd,
        'select_candidate',
        lambda *args, **kwargs: {
            'task_id': 't1',
            'score': 5,
            'reasons': ['status next'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        },
    )

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=True,
        json_lines=False,
        explain=False,
        score_config=None,
        lease=False,
        force=False,
        ttl_minutes=5,
        agent='agent-1',
    )

    assert diagnostics_cmd.run_focus(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['available'] is True
    assert payload['leased'] is False
    assert payload['convergence']['summary']['tracked_peers'] == 2
    assert payload['warnings'] == ['peer stale']


def test_diagnostics_focus_json_emits_closeout_plan_from_handoff_json_truth(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    write_json_mapping_file(
        paths.handoffs_dir / 't1.json',
        {
            'task_id': 't1',
            'agent_id': 'agent-1',
            'status': 'next',
            'task_branch': 'task/t1',
            'execution_id': 'exec-1',
            'execution_disposition': 'handoff',
            'next_action': 'Close the proof pack.',
            'spec_refs': ['openspec/changes/kernel-convergence/proposal.md'],
            'transition_capsule': {
                'subject_kind': 'task',
                'subject_id': 't1',
                'execution_id': 'exec-1',
                'execution_disposition': 'handoff',
                'next_action': 'Close the proof pack.',
                'spec_refs': ['openspec/changes/kernel-convergence/proposal.md'],
            },
        },
        indent=2,
    )
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            paths,
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                    'responsible_agent_id': 'agent-1',
                    'handoff_json_ref': 'agents/handoffs/t1.json',
                }
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'coordination_task_ids': ['t1'],
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        diagnostics_cmd,
        'select_candidate',
        lambda *args, **kwargs: {
            'task_id': 't1',
            'score': 5,
            'reasons': ['tail close'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        },
    )
    monkeypatch.setattr(diagnostics_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=True,
        json_lines=False,
        explain=False,
        score_config=None,
        lease=False,
        force=False,
        ttl_minutes=5,
        agent='agent-1',
    )

    assert diagnostics_cmd.run_focus(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['task_id'] == 't1'
    assert payload['closeout_plan']['state'] == 'closeout-gap'
    assert payload['closeout_plan']['label'] == 'closeout residue'
    assert payload['closeout_plan']['handoff_json_ref'] == 'agents/handoffs/t1.json'
    assert payload['closeout_plan']['next_action'] == 'Close the proof pack.'
    assert payload['closeout_plan']['priority_kinds'] == ['closeout-gap']
    assert payload['closeout_plan']['closeout_gap_fields'] == [
        'owner_surface',
        'proof_closure',
        'file_manifest',
    ]
    assert payload['closeout_plan']['recovery_commands'] == [
        'di-effect test run --kernel-convergence-close-first'
    ]
    assert payload['closeout_plan']['proof_commands'] == [
        'di-effect test run --kernel-convergence-close-first'
    ]
    assert payload['closeout_plan']['closeout_commands'] == [
        'di-effect repo task-branch closeout task/t1 [--delete]'
    ]


def test_diagnostics_focus_force_lease_propagates_force_note(monkeypatch):
    leased = []

    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={'t1': {'id': 't1', 'status': 'next'}},
            leases={},
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        diagnostics_cmd,
        'select_candidate',
        lambda *args, **kwargs: {
            'task_id': 't1',
            'score': 5,
            'reasons': ['status next'],
            'stale': True,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        },
    )
    monkeypatch.setattr(diagnostics_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_agent_observation_gate',
        lambda *args, **kwargs: {'awareness': {}, 'agent_view': {}, 'error': ''},
    )
    monkeypatch.setattr(diagnostics_cmd, 'run_lease_acquire', lambda args: leased.append(args) or 0)

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=False,
        json_lines=False,
        explain=False,
        score_config=None,
        lease=True,
        force=True,
        force_note='Reclaim the stale forced closeout before new scope.',
        ttl_minutes=5,
        agent='agent-1',
    )

    assert diagnostics_cmd.run_focus(args) == 0
    assert leased[0].task_id == 't1'
    assert leased[0].force_note == 'Reclaim the stale forced closeout before new scope.'


def test_diagnostics_focus_force_lease_requires_force_note(monkeypatch):
    captured = {}

    def _fake_fail(message, code=1):  # noqa: ANN001
        captured['message'] = message
        captured['code'] = code
        return 7

    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={'t1': {'id': 't1', 'status': 'next'}},
            leases={},
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(diagnostics_cmd, 'fail', _fake_fail)

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=False,
        json_lines=False,
        explain=False,
        score_config=None,
        lease=True,
        force=True,
        ttl_minutes=5,
        agent='agent-1',
    )

    assert diagnostics_cmd.run_focus(args) == 7
    assert captured['message'] == (
        'Focus lease acquisition with --force requires --force-note explaining why this '
        'break-glass takeover is necessary now.'
    )


def test_diagnostics_focus_json_blocks_lease_when_current_heartbeat_is_missing(
    monkeypatch,
    capsys,
):
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                    'responsible_agent_id': 'agent-1',
                    'handoff_json_ref': 'agents/handoffs/t1.json',
                    'transition_capsule': {
                        'execution_disposition': 'handoff',
                        'next_action': 'Resume the closeout pack.',
                    },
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
            convergence={'summary': {'tracked_peers': 1}},
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        diagnostics_cmd,
        'select_candidate',
        lambda *args, **kwargs: {
            'task_id': 't1',
            'score': 5,
            'reasons': ['status next'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        },
    )
    monkeypatch.setattr(diagnostics_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=True,
        json_lines=False,
        explain=False,
        score_config=None,
        lease=True,
        force=False,
        force_note='',
        ttl_minutes=5,
        agent='agent-1',
    )

    assert diagnostics_cmd.run_focus(args) == 1
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['task_id'] == 't1'
    assert payload['available'] is False
    assert payload['leased'] is False
    assert payload['blocked'] is True
    assert payload['status'] == 'blocked'
    assert payload['message'].startswith('Agent agent-1 is missing heartbeat')
    assert payload['blocking_reasons'] == [
        (
            'Agent agent-1 is missing heartbeat; this agent may be operating on stale memory; '
            'refusing focus recommendation for task t1 until current control-plane state is observed.'
        )
    ]
    assert payload['remediation'] == [
        {
            'tool': 'agents_pulse',
            'command': 'di-effect agents pulse --silent',
            'silent': True,
            'message': 'Refresh the current agent heartbeat before retrying.',
        }
    ]
    assert payload['closeout_plan']['state'] == 'closeout-gap'
    assert payload['closeout_plan']['next_action'] == 'Resume the closeout pack.'
    assert payload['convergence']['summary']['tracked_peers'] == 1
    assert payload['awareness']['agent_view']['observation_state'] == 'missing-heartbeat'
    assert payload['awareness']['summary']['tracked_agents'] == 1
    assert payload['awareness']['summary']['active_agents'] == 0
    assert payload['awareness']['agents'] == [payload['awareness']['agent_view']]


def test_diagnostics_doctor_human(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'), include_execution_store=True)
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            paths,
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-1',
                    'ts': '2026-04-21T10:00:00Z',
                    'agent': 'agent-2',
                    'task_id': 't1',
                    'message': 'One more proof pass needed.',
                },
                {
                    'type': 'task.handoff',
                    'event_id': 'evt-2',
                    'ts': '2026-04-21T10:05:00Z',
                    'agent': 'agent-2',
                    'task_id': 't1',
                },
            ],
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'now',
                    'responsible_agent_id': 'agent-1',
                    'handoff_json_ref': 'agents/handoffs/t1.json',
                    'transition_capsule': {
                        'execution_disposition': 'handoff',
                        'next_action': 'Resume from handoff capsule.',
                    },
                },
                't2': {
                    'id': 't2',
                    'status': 'now',
                    'responsible_agent_id': 'agent-2',
                },
            },
            projection_counts={'ready': 1},
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['t1'],
                    'directive_id': 'repo.command_plane_convergence',
                    'directive_revision': 0,
                    'observed_event_id': '',
                    'observed_ts': '',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'active_task_ids': ['t2'],
                    'coordination_task_ids': ['t1'],
                    'observed_event_id': 'evt-2',
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                },
            ],
            derive_awareness=True,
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
        diagnostics_cmd, 'state_projection_warnings', lambda tasks, projection: ['p1']
    )
    monkeypatch.setattr(
        diagnostics_cmd,
        'analyze_state',
        lambda tasks, leases: {'warnings': ['w1'], 'suggestions': ['s1']},
    )
    monkeypatch.setattr(
        diagnostics_cmd,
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
    args = SimpleNamespace(json=False, json_lines=False, agent='agent-1')

    assert diagnostics_cmd.run_doctor(args) == 0
    out = capsys.readouterr().out
    assert 'Control Plane Diagnostics' in out
    assert 'Coordination Awareness' in out
    assert 'Agent Coordination' in out
    assert 'Coordination Priorities' in out
    assert 'Coordination Edges' in out
    assert 'Recent Coordination' in out
    assert '[selected] agent-1' in out
    assert 'agent-1 <-> agent-2: tasks t1; reasons handoff, note' in out
    assert 'agent-2 handed off t1' in out
    assert 'peer active t2' in out
    assert 'di-effect agents observe --task t1' in out
    assert 'Directive' in out
    assert 'Agent drift: agent-1 r0->1' in out
    assert 'Execution Mode' in out
    assert 'Warnings' in out
    assert 'w1' in out
    assert 'p1' in out
