"""Tests coordination-priority focus visibility overrides."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.operations.diagnostics as diagnostics_cmd
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file
from tests.unit.di_effect_cli._control_plane import make_agents_paths
from tests.unit.di_effect_cli._control_plane import make_control_plane_snapshot

# ============================================================================
# Tests
# ============================================================================


def test_diagnostics_focus_does_not_override_non_pending_stalled_coordination_task(
    monkeypatch,
    capsys,
):
    calls = []

    def _select(tasks, leases, include_stale, avoid_overlap, score_config):  # noqa: ANN001
        task_ids = sorted(tasks)
        calls.append(task_ids)
        if task_ids == ['t1', 't2']:
            return {
                'task_id': 't2',
                'score': 9,
                'reasons': ['status next'],
                'stale': False,
                'overlap': [],
                'blocked_overlap': [],
                'shared_overlap': [],
            }
        return {
            'task_id': 't1',
            'score': 4,
            'reasons': ['status next'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        }

    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-2',
                    'ts': '2026-04-21T10:09:00Z',
                    'agent': 'agent-1',
                    'task_id': 't1',
                    'message': 'Kernel protocol changed again.',
                }
            ],
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                    'responsible_agent_id': 'agent-1',
                    'subject_ids': ['repo.kernel'],
                },
                't2': {
                    'id': 't2',
                    'status': 'next',
                    'responsible_agent_id': 'agent-1',
                },
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['t1'],
                    'observed_event_id': 'evt-1',
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'coordination_task_ids': ['t1'],
                    'coordination_subject_ids': ['repo.kernel'],
                    'observed_ts': '2026-04-21T10:00:00Z',
                    'age_seconds': 130,
                },
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(diagnostics_cmd, 'select_candidate', _select)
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
    assert calls == [['t1', 't2']]
    assert payload['task_id'] == 't2'
    assert payload.get('coordination_priority_override') is not True
    assert payload.get('coordination_priority_kinds') in (None, [])
    assert payload['coordination_actions'] == []


def test_diagnostics_focus_prioritizes_pending_stalled_coordination_task(monkeypatch, capsys):
    calls = []

    def _select(tasks, leases, include_stale, avoid_overlap, score_config):  # noqa: ANN001
        task_ids = sorted(tasks)
        calls.append(task_ids)
        if task_ids == ['t1', 't2']:
            return {
                'task_id': 't2',
                'score': 9,
                'reasons': ['status next'],
                'stale': False,
                'overlap': [],
                'blocked_overlap': [],
                'shared_overlap': [],
            }
        return {
            'task_id': 't1',
            'score': 4,
            'reasons': ['status next'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        }

    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            events=[
                {
                    'type': 'note',
                    'event_id': 'evt-2',
                    'ts': '2026-04-21T10:09:00Z',
                    'agent': 'agent-1',
                    'task_id': 't1',
                    'message': 'Kernel protocol changed again.',
                }
            ],
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                    'responsible_agent_id': 'agent-2',
                    'subject_ids': ['repo.kernel'],
                },
                't2': {
                    'id': 't2',
                    'status': 'next',
                    'responsible_agent_id': 'agent-2',
                },
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['t1'],
                    'observed_event_id': 'evt-2',
                    'observed_ts': '2026-04-21T10:09:00Z',
                    'age_seconds': 10,
                },
                {
                    'agent_id': 'agent-2',
                    'coordination_task_ids': ['t1'],
                    'coordination_subject_ids': ['repo.kernel'],
                    'observed_ts': '2026-04-21T10:00:00Z',
                    'age_seconds': 130,
                },
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(diagnostics_cmd, 'select_candidate', _select)
    monkeypatch.setattr(diagnostics_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=True,
        json_lines=False,
        explain=False,
        score_config=None,
        lease=False,
        force=True,
        ttl_minutes=5,
        agent='agent-2',
    )

    assert diagnostics_cmd.run_focus(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert calls == [['t1', 't2'], ['t1']]
    assert payload['task_id'] == 't1'
    assert payload['coordination_priority_override'] is True
    assert payload['coordination_priority_kinds'] == ['stalled-observation-gap']
    assert payload['awareness']['agent_view']['observation_state'] == 'stale-heartbeat'
    assert payload['awareness']['agent_view']['observation_lag_seconds'] == 540
    assert payload['awareness']['agent_view']['observation_summary'] == (
        'heartbeat stale; repo coordination state may have drifted'
    )
    assert payload['awareness']['agent_view']['observation_followup_command'] == ''
    assert payload['coordination_actions'] == [
        {
            'agent_ids': ['agent-1', 'agent-2'],
            'task_ids': ['t1'],
            'reasons': ['subject', 'note'],
            'direction': 'mutual',
            'pending_observation_gaps': 1,
            'pending_observation_agent_ids': ['agent-2'],
            'observation_gap_state': 'pending',
            'kind': 'pending-observation-gap',
            'severity': 'action',
        }
    ]


def test_focus_coordination_actions_orders_current_claim_before_peer_claim():
    actions = diagnostics_cmd._focus_coordination_actions(  # noqa: SLF001
        {
            'coordination_actions': [
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t-peer'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-1'],
                    'claimed': True,
                    'claimed_by_agent_id': 'agent-2',
                },
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t-self'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-1'],
                    'claimed': True,
                    'claimed_by_agent_id': 'agent-1',
                },
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t-open'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-1'],
                },
            ]
        },
        agent_id='agent-1',
    )

    assert [action['task_ids'] for action in actions] == [['t-self'], ['t-open'], ['t-peer']]


def test_focus_coordination_actions_treats_reclaimable_peer_claim_like_open_debt():
    actions = diagnostics_cmd._focus_coordination_actions(  # noqa: SLF001
        {
            'coordination_actions': [
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t-peer-active'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-1'],
                    'claimed': True,
                    'claimed_by_agent_id': 'agent-2',
                },
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t-peer-stale'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-1'],
                    'claimed': True,
                    'claimed_by_agent_id': 'agent-2',
                    'claim_state': 'stale-owner',
                    'claimed_reclaimable': True,
                },
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t-open'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-1'],
                },
            ]
        },
        agent_id='agent-1',
    )

    assert [action['task_ids'] for action in actions] == [
        ['t-peer-stale'],
        ['t-open'],
        ['t-peer-active'],
    ]


def test_diagnostics_focus_does_not_override_peer_claimed_coordination_task(monkeypatch, capsys):
    calls = []

    def _select(tasks, leases, include_stale, avoid_overlap, score_config):  # noqa: ANN001
        task_ids = sorted(tasks)
        calls.append(task_ids)
        return {
            'task_id': 't2',
            'score': 9,
            'reasons': ['status next'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        }

    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                    'responsible_agent_id': 'agent-2',
                },
                't2': {
                    'id': 't2',
                    'status': 'next',
                    'responsible_agent_id': 'agent-2',
                },
            },
            heartbeats=[
                {
                    'agent_id': 'agent-2',
                    'coordination_task_ids': ['t1'],
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(
        diagnostics_cmd,
        'project_agent_awareness',
        lambda *args, **kwargs: {
            'coordination_actions': [
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t1'],
                    'reasons': ['note'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-2'],
                    'claimed': True,
                    'claimed_by_agent_id': 'agent-1',
                }
            ]
        },
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(diagnostics_cmd, 'select_candidate', _select)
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
        agent='agent-2',
    )

    assert diagnostics_cmd.run_focus(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert calls == [['t1', 't2']]
    assert payload['task_id'] == 't2'
    assert payload.get('coordination_priority_override') is not True
    assert payload.get('coordination_priority_kinds') in (None, [])
    assert payload['coordination_actions'] == []


def test_diagnostics_focus_overrides_reclaimable_peer_claimed_coordination_task(
    monkeypatch,
    capsys,
):
    calls = []

    def _select(tasks, leases, include_stale, avoid_overlap, score_config):  # noqa: ANN001
        task_ids = sorted(tasks)
        calls.append(task_ids)
        if task_ids == ['t1', 't2']:
            return {
                'task_id': 't2',
                'score': 9,
                'reasons': ['status next'],
                'stale': False,
                'overlap': [],
                'blocked_overlap': [],
                'shared_overlap': [],
            }
        return {
            'task_id': 't1',
            'score': 4,
            'reasons': ['coordination reclaim'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        }

    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            make_agents_paths(Path('/tmp/unused'), include_execution_store=True),
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                    'responsible_agent_id': 'agent-2',
                },
                't2': {
                    'id': 't2',
                    'status': 'next',
                    'responsible_agent_id': 'agent-2',
                },
            },
            heartbeats=[
                {
                    'agent_id': 'agent-2',
                    'coordination_task_ids': ['t1'],
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
    )
    monkeypatch.setattr(
        diagnostics_cmd,
        'project_agent_awareness',
        lambda *args, **kwargs: {
            'coordination_actions': [
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t1'],
                    'reasons': ['note'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-2'],
                    'claimed': True,
                    'claimed_by_agent_id': 'agent-1',
                    'claim_state': 'stale-owner',
                    'claimed_reclaimable': True,
                }
            ]
        },
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(diagnostics_cmd, 'select_candidate', _select)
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
        agent='agent-2',
    )

    assert diagnostics_cmd.run_focus(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert calls == [['t1', 't2'], ['t1']]
    assert payload['task_id'] == 't1'
    assert payload['coordination_priority_override'] is True
    assert payload['coordination_priority_kinds'] == ['pending-observation-gap']
    assert payload['coordination_actions'] == [
        {
            'agent_ids': ['agent-1', 'agent-2'],
            'task_ids': ['t1'],
            'reasons': ['note'],
            'kind': 'pending-observation-gap',
            'severity': 'action',
            'pending_observation_agent_ids': ['agent-2'],
            'claimed': True,
            'claimed_by_agent_id': 'agent-1',
            'claim_state': 'stale-owner',
            'claimed_reclaimable': True,
        }
    ]


def test_diagnostics_focus_prioritizes_closeout_gap_from_handoff_json_truth(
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
        },
        indent=2,
    )
    calls = []

    def _select(tasks, leases, include_stale, avoid_overlap, score_config):  # noqa: ANN001
        task_ids = sorted(tasks)
        calls.append(task_ids)
        if task_ids == ['t1', 't2']:
            return {
                'task_id': 't2',
                'score': 9,
                'reasons': ['status next'],
                'stale': False,
                'overlap': [],
                'blocked_overlap': [],
                'shared_overlap': [],
            }
        return {
            'task_id': 't1',
            'score': 4,
            'reasons': ['tail close'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        }

    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(diagnostics_cmd, 'select_candidate', _select)
    monkeypatch.setattr(diagnostics_cmd, 'get_agent_id', lambda args: args.agent)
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
                },
                't2': {
                    'id': 't2',
                    'status': 'next',
                    'responsible_agent_id': 'agent-1',
                },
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
    assert calls == [['t1', 't2'], ['t1']]
    assert payload['task_id'] == 't1'
    assert payload['coordination_priority_override'] is True
    assert payload['coordination_priority_kinds'] == ['closeout-gap']
    assert payload['coordination_actions'] == []


def test_diagnostics_focus_prioritizes_active_break_glass_task_over_score_candidate(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = make_agents_paths(tmp_path, include_execution_store=True)
    calls = []

    def _select(tasks, leases, include_stale, avoid_overlap, score_config):  # noqa: ANN001
        _ = leases, include_stale, avoid_overlap, score_config
        task_ids = sorted(tasks)
        calls.append(task_ids)
        if task_ids == ['t1', 't2']:
            return {
                'task_id': 't2',
                'score': 9,
                'reasons': ['status next'],
                'stale': False,
                'overlap': [],
                'blocked_overlap': [],
                'shared_overlap': [],
            }
        return {
            'task_id': 't1',
            'score': 4,
            'reasons': ['tail close'],
            'stale': False,
            'overlap': [],
            'blocked_overlap': [],
            'shared_overlap': [],
        }

    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(diagnostics_cmd, 'select_candidate', _select)
    monkeypatch.setattr(diagnostics_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        diagnostics_cmd,
        'resolve_control_plane_snapshot',
        lambda: make_control_plane_snapshot(
            paths,
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'now',
                    'responsible_agent_id': 'agent-1',
                },
                't2': {
                    'id': 't2',
                    'status': 'next',
                    'responsible_agent_id': 'agent-1',
                },
            },
            leases={
                't1': {
                    'task_id': 't1',
                    'agent': 'agent-1',
                    'stale': False,
                    'forced': True,
                    'force_override_reasons': ['closeout-debt-override'],
                }
            },
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'active_task_ids': ['t1'],
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                }
            ],
            derive_awareness=True,
        ),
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
    assert calls == [['t1', 't2'], ['t1']]
    assert payload['task_id'] == 't1'
    assert payload['coordination_priority_override'] is True
    assert payload['coordination_priority_kinds'] == ['break-glass']
    assert payload['coordination_actions'] == []
