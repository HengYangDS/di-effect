"""Tests agent runtime pulse, watch, and control-loop command flows."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.operations.control_loops as runtime_cmd
from tests.unit.di_effect_cli._control_plane import make_agents_paths
from tests.unit.di_effect_cli._control_plane import make_control_plane_snapshot
from tests.unit.di_effect_cli._control_plane import patch_checkout_single_writer

# ============================================================================
# Tests
# ============================================================================


def test_runtime_pulse_and_watch(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path)
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.board_file.write_text('board', encoding='utf-8')
    ack_calls = []
    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    patch_checkout_single_writer(monkeypatch, runtime_cmd)

    monkeypatch.setattr(
        runtime_cmd, 'refresh_agent_presence', lambda agent_id, snapshot, **kwargs: None
    )
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1', 'responsible_agent_id': 'agent-1'}},
            leases={'t1': {'task_id': 't1', 'agent': 'agent-1', 'stale': False}},
        ),
    )
    monkeypatch.setattr(
        runtime_cmd,
        'load_leases',
        lambda *, paths=None: {
            't1': {'task_id': 't1', 'agent': 'agent-1', 'path': tmp_path / 'c.lock'}
        },
    )
    monkeypatch.setattr(runtime_cmd, 'touch_lease_file', lambda path, **kwargs: None)
    monkeypatch.setattr(runtime_cmd, 'append_event', lambda event, **kwargs: None)
    monkeypatch.setattr(
        runtime_cmd,
        'ack_agent_observation',
        lambda agent_id, snapshot, **kwargs: ack_calls.append(
            {'agent_id': agent_id, 'snapshot': snapshot, **kwargs}
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)

    assert runtime_cmd._pulse_agent('agent-1', silent=False, quiet=True) == 0
    assert ack_calls[-1]['coordination_task_ids'] == ['t1']

    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'run_doctor', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_focus', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': ['w']})
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=False,
        daemon=False,
        pulse=True,
        doctor=True,
        focus=True,
        board=True,
        focus_lease=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_minutes=1,
        max_cycles=1,
    )
    assert runtime_cmd.run_watch(args) == 0


def test_runtime_autopilot_auto_release_acknowledges_latest_note(monkeypatch):
    paths = make_agents_paths(Path('/tmp/unused'))
    releases = []
    events = []
    ack_calls = []

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={
                't1': {
                    'id': 't1',
                    'status': 'next',
                    'updated': '2026-04-21T09:00:00Z',
                }
            },
            leases={'t1': {'task_id': 't1', 'agent': 'agent-1', 'stale': False}},
        ),
    )
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(
        runtime_cmd,
        'release_task_lease',
        lambda task_id, agent_id, status: releases.append((task_id, agent_id, status)) or 0,
    )
    monkeypatch.setattr(runtime_cmd, 'append_event', lambda event, **kwargs: events.append(event))
    monkeypatch.setattr(
        runtime_cmd,
        'ack_agent_observation',
        lambda agent_id, snapshot, **kwargs: ack_calls.append(
            {'agent_id': agent_id, 'snapshot': snapshot, **kwargs}
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
    monkeypatch.setattr(
        runtime_cmd,
        'datetime',
        SimpleNamespace(now=lambda _tz=None: runtime_cmd.parse_ts('2026-04-21T10:00:00Z')),
    )
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        max_leases=1,
        quiet=True,
        json_lines=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_minutes=1,
        sync_files=False,
        auto_release_idle=True,
        release_after_min=5,
        release_status='keep',
        auto_commit=False,
        auto_commit_plan=False,
        auto_push=False,
        git_config=None,
        json_tag='',
        max_cycles=1,
    )

    assert runtime_cmd.run_autopilot(args) == 0
    assert releases == [('t1', 'agent-1', 'next')]
    assert events == [
        {
            'type': 'note',
            'agent': 'agent-1',
            'task_id': 't1',
            'message': 'auto-release idle (60m)',
        }
    ]
    assert ack_calls[-1]['coordination_task_ids'] == ['t1']


def test_runtime_pulse_blocks_shared_checkout_session_conflict(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path)
    captured = {}

    def _fake_fail(message, code=1):  # noqa: ANN001
        captured['message'] = message
        captured['code'] = code
        return 7

    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    patch_checkout_single_writer(
        monkeypatch,
        runtime_cmd,
        error='Checkout conflict: pid=101, pid=202.',
    )
    monkeypatch.setattr(runtime_cmd, 'fail', _fake_fail)
    monkeypatch.setattr(
        runtime_cmd,
        '_pulse_agent',
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError('unexpected pulse')),
    )

    args = SimpleNamespace(agent='agent-1', silent=False)

    assert runtime_cmd.run_pulse(args) == 7
    assert captured['message'] == 'Checkout conflict: pid=101, pid=202.'


def test_runtime_watch_blocks_shared_checkout_session_conflict(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path)
    captured = {}

    def _fake_fail(message, code=1):  # noqa: ANN001
        captured['message'] = message
        captured['code'] = code
        return 7

    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    patch_checkout_single_writer(
        monkeypatch,
        runtime_cmd,
        error='Checkout conflict: pid=101, pid=202.',
    )
    monkeypatch.setattr(runtime_cmd, 'fail', _fake_fail)
    monkeypatch.setattr(
        runtime_cmd,
        'time',
        SimpleNamespace(
            sleep=lambda _value: (_ for _ in ()).throw(AssertionError('unexpected sleep'))
        ),
    )

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=False,
        board=False,
        focus_lease=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 7
    assert captured['message'] == 'Checkout conflict: pid=101, pid=202.'


def test_runtime_watch_quiet_warnings(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(
        runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': ['w1', 'w2']}
    )
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=True,
        focus=False,
        board=False,
        focus_lease=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_minutes=1,
        max_cycles=1,
    )
    assert runtime_cmd.run_watch(args) == 0
    out = capsys.readouterr().out
    assert 'Watch Warnings' in out
    assert 'w1' in out
    assert 'w2' in out


def test_runtime_watch_quiet_focus_lease_uses_prioritized_candidate(monkeypatch):
    paths = make_agents_paths(Path('/tmp/unused'))
    leased = []

    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}, 't2': {'id': 't2'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        runtime_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't2', 'stale': False},
    )
    monkeypatch.setattr(runtime_cmd, 'project_agent_awareness', lambda *args, **kwargs: {})
    monkeypatch.setattr(
        runtime_cmd,
        'prioritize_focus_candidate',
        lambda candidate, **kwargs: {
            **candidate,
            'task_id': 't1',
            'coordination_priority_override': True,
        },
    )
    monkeypatch.setattr(runtime_cmd, 'run_lease_acquire', lambda args: leased.append(args) or 0)
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=True,
        board=False,
        focus_lease=True,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 0
    assert leased[0].task_id == 't1'


def test_runtime_watch_quiet_focus_lease_propagates_lease_block_failure(monkeypatch):
    paths = make_agents_paths(Path('/tmp/unused'))
    leased = []

    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        runtime_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't1', 'stale': False},
    )
    monkeypatch.setattr(runtime_cmd, 'project_agent_awareness', lambda *args, **kwargs: {})
    monkeypatch.setattr(
        runtime_cmd,
        'prioritize_focus_candidate',
        lambda candidate, **kwargs: candidate,
    )
    monkeypatch.setattr(
        runtime_cmd,
        'run_lease_acquire',
        lambda args: leased.append(args) or 17,
    )
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=True,
        board=False,
        focus_lease=True,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 17
    assert leased[0].task_id == 't1'


def test_runtime_watch_quiet_focus_lease_propagates_force_note(monkeypatch):
    paths = make_agents_paths(Path('/tmp/unused'))
    leased = []

    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        runtime_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't1', 'stale': True},
    )
    monkeypatch.setattr(runtime_cmd, 'project_agent_awareness', lambda *args, **kwargs: {})
    monkeypatch.setattr(
        runtime_cmd,
        'prioritize_focus_candidate',
        lambda candidate, **kwargs: candidate,
    )
    monkeypatch.setattr(runtime_cmd, 'run_lease_acquire', lambda args: leased.append(args) or 0)
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=True,
        board=False,
        focus_lease=True,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=True,
        force_note='Reclaim the stale forced closeout before new scope.',
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 0
    assert leased[0].task_id == 't1'
    assert leased[0].force_note == 'Reclaim the stale forced closeout before new scope.'


def test_runtime_watch_quiet_focus_lease_reports_start_contract_gap(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))
    leased = []

    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        runtime_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't1', 'stale': False},
    )
    monkeypatch.setattr(runtime_cmd, 'project_agent_awareness', lambda *args, **kwargs: {})
    monkeypatch.setattr(
        runtime_cmd,
        'prioritize_focus_candidate',
        lambda candidate, **kwargs: {
            **candidate,
            'start_ready': False,
            'start_gap_fields': ['owner_surface', 'proof_closure'],
            'start_contract': {
                'owner_surface': '',
                'proof_closure': '',
                'integration_destination': 'dev',
                'projection_policy': 'source-before-projection',
                'rollback_boundary': 'branch:task/t1',
                'file_manifest': ['packages/t1.py'],
                'start_gap_fields': ['owner_surface', 'proof_closure'],
                'start_ready': False,
            },
        },
    )
    monkeypatch.setattr(runtime_cmd, 'run_lease_acquire', lambda args: leased.append(args) or 0)
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=True,
        board=False,
        focus_lease=True,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        force_note='',
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 0
    assert leased == []
    out = capsys.readouterr().out
    assert 'Watch Start Gate' in out
    assert 'start gaps: owner_surface, proof_closure' in out
    assert 'files: packages/t1.py' in out


def test_runtime_watch_quiet_reports_closeout_plan_context(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))

    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        runtime_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't2', 'stale': False},
    )
    monkeypatch.setattr(runtime_cmd, 'project_agent_awareness', lambda *args, **kwargs: {})
    monkeypatch.setattr(
        runtime_cmd,
        'prioritize_focus_candidate',
        lambda candidate, **kwargs: {
            **candidate,
            'task_id': 't1',
            'coordination_priority_override': True,
            'coordination_priority_kinds': ['closeout-gap'],
            'closeout_plan': {
                'state': 'closeout-gap',
                'label': 'closeout residue',
                'operator_hint': (
                    'Fill the missing handoff closeout contract, run the recorded proof, '
                    'and close the task before opening new scope.'
                ),
                'next_action': 'Close the proof pack.',
                'closeout_gap_fields': ['owner_surface', 'proof_closure'],
                'proof_commands': ['pytest tests/unit/di_effect_cli/test_agents_task_handoff.py'],
                'closeout_commands': ['di-effect repo task-branch closeout task/t1 [--delete]'],
                'break_glass_note': '',
            },
        },
    )
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=True,
        board=False,
        focus_lease=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        force_note='',
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 0
    out = capsys.readouterr().out
    assert 'Watch Coordination' in out
    assert 'closeout residue' in out
    assert 'Fill the missing handoff closeout contract' in out
    assert 'next: Close the proof pack.' in out
    assert 'gaps: owner_surface, proof_closure' in out
    assert 'prove: pytest tests/unit/di_effect_cli/test_agents_task_handoff.py' in out
    assert 'close: di-effect repo task-branch closeout task/t1 [--delete]' in out


def test_runtime_watch_rejects_force_focus_lease_without_force_note(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path)
    captured = {}

    def _fake_fail(message, code=1):  # noqa: ANN001
        captured['message'] = message
        captured['code'] = code
        return 7

    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, 'fail', _fake_fail)

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=True,
        board=False,
        focus_lease=True,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=True,
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 7
    assert captured['message'] == (
        'Watch lease acquisition with --force requires --force-note explaining why this '
        'break-glass takeover is necessary now.'
    )


def test_runtime_watch_quiet_reports_claimed_coordination_context(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))

    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        runtime_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't1', 'stale': False},
    )
    monkeypatch.setattr(
        runtime_cmd,
        'project_agent_awareness',
        lambda *args, **kwargs: {
            'coordination_actions': [
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t1'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-1'],
                    'claimed': True,
                    'claimed_by_agent_id': 'agent-1',
                    'escalated': True,
                    'coordination_cycle': 2,
                }
            ]
        },
    )
    monkeypatch.setattr(
        runtime_cmd,
        'prioritize_focus_candidate',
        lambda candidate, **kwargs: {**candidate, 'coordination_priority_override': True},
    )
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=True,
        board=False,
        focus_lease=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 0
    out = capsys.readouterr().out
    assert 'Watch Coordination' in out
    assert 'Claimed by' in out
    assert 'agent-1' in out
    assert 'pending-observation-gap: claimed by agent-1; escalated; cycle 2' in out


def test_runtime_watch_quiet_reports_stuck_coordination_owner(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))

    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        runtime_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't1', 'stale': False},
    )
    monkeypatch.setattr(
        runtime_cmd,
        'project_agent_awareness',
        lambda *args, **kwargs: {
            'coordination_actions': [
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t1'],
                    'kind': 'handoff-sync',
                    'severity': 'blocking',
                    'claimed': True,
                    'claimed_by_agent_id': 'agent-2',
                    'claim_state': 'stuck-owner',
                    'claimed_reclaimable': True,
                    'claim_takeover_now': True,
                    'claim_takeover_overdue_seconds': 12,
                    'blocking_escalation_in_seconds': 30,
                }
            ]
        },
    )
    monkeypatch.setattr(
        runtime_cmd,
        'prioritize_focus_candidate',
        lambda candidate, **kwargs: {**candidate, 'coordination_priority_override': True},
    )
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=True,
        board=False,
        focus_lease=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 0
    out = capsys.readouterr().out
    assert 'Watch Coordination' in out
    assert (
        'handoff-sync: claimed by agent-2; owner stuck; takeover now; overdue 12s; escalates in 30s'
        in out
    )


def test_runtime_watch_quiet_reports_observation_state_when_agent_is_blind(
    monkeypatch,
    capsys,
):
    paths = make_agents_paths(Path('/tmp/unused'))

    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        runtime_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't1', 'stale': False},
    )
    monkeypatch.setattr(
        runtime_cmd,
        'project_agent_awareness',
        lambda *args, **kwargs: {
            'agents': {
                'agent-1': {
                    'agent_id': 'agent-1',
                    'heartbeat_present': False,
                    'unread_count': 2,
                    'sync_targets': [],
                    'inbox': [],
                }
            },
            'coordination_actions': [
                {
                    'agent_ids': ['agent-1', 'agent-2'],
                    'task_ids': ['t1'],
                    'kind': 'pending-observation-gap',
                    'severity': 'action',
                    'pending_observation_agent_ids': ['agent-1'],
                }
            ],
        },
    )
    monkeypatch.setattr(
        runtime_cmd,
        'prioritize_focus_candidate',
        lambda candidate, **kwargs: {**candidate, 'coordination_priority_override': True},
    )
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        quiet=True,
        daemon=False,
        pulse=False,
        doctor=False,
        focus=True,
        board=False,
        focus_lease=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_minutes=1,
        max_cycles=1,
    )

    assert runtime_cmd.run_watch(args) == 0
    out = capsys.readouterr().out
    assert 'Watch Coordination' in out
    assert 'observation: missing heartbeat; this agent may be operating on stale memory' in out


def test_candidate_coordination_line_surfaces_force_required_for_peer_claim():
    line = runtime_cmd._candidate_coordination_line(  # noqa: SLF001
        {
            'kind': 'handoff-sync',
            'claimed_by_agent_id': 'agent-2',
            'claim_state': 'active',
            'claim_takeover_requires_force': True,
            'claim_takeover_in_seconds': 30,
        },
        agent_id='agent-1',
    )

    assert line == 'handoff-sync: claimed by agent-2; force required; takeover in 30s'


def test_runtime_pulse_no_leases_human(monkeypatch, capsys):
    monkeypatch.setattr(
        runtime_cmd, 'refresh_agent_presence', lambda agent_id, snapshot, **kwargs: None
    )
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None: make_control_plane_snapshot(
            paths or make_agents_paths(Path('/tmp/unused')),
            tasks={},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'load_leases', lambda *, paths=None: {})
    monkeypatch.setattr(runtime_cmd, 'sync_control_plane_views', lambda *args, **kwargs: None)

    assert runtime_cmd._pulse_agent('agent-1', silent=False, quiet=False) == 0
    out = capsys.readouterr().out
    assert 'Agent Pulse' in out
    assert 'agent-1' in out
    assert 'No leases found.' in out
