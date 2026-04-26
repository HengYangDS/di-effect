"""Tests agent runtime autopilot command flows and score handling."""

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


def test_runtime_autopilot(monkeypatch):
    paths = make_agents_paths(Path('/tmp/unused'))
    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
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
    monkeypatch.setattr(runtime_cmd, 'leases_for_agent', lambda agent, leases: [])
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(runtime_cmd, 'select_candidate', lambda *args, **kwargs: None)
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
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
        auto_release_idle=False,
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


def test_runtime_autopilot_uses_prioritized_candidate(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path)
    leased = []

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}, 't2': {'id': 't2'}},
            leases={},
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
    monkeypatch.setattr(runtime_cmd, 'leases_for_agent', lambda agent, leases: [])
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
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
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
        auto_release_idle=False,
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
    assert leased[0].task_id == 't1'


def test_runtime_autopilot_propagates_lease_block_failure(monkeypatch):
    paths = make_agents_paths(Path('/tmp/unused'))
    leased = []

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
            heartbeats=[
                {
                    'agent_id': 'agent-1',
                    'observed_ts': '2026-04-21T10:05:00Z',
                    'age_seconds': 10,
                }
            ],
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'leases_for_agent', lambda agent, leases: [])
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
        'resolve_agent_observation_gate',
        lambda *args, **kwargs: {'awareness': {}, 'agent_view': {}, 'error': ''},
    )
    monkeypatch.setattr(
        runtime_cmd,
        'run_lease_acquire',
        lambda args: leased.append(args) or 17,
    )
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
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
        auto_release_idle=False,
        release_after_min=5,
        release_status='keep',
        auto_commit=False,
        auto_commit_plan=False,
        auto_push=False,
        git_config=None,
        json_tag='',
        max_cycles=1,
    )

    assert runtime_cmd.run_autopilot(args) == 17
    assert leased[0].task_id == 't1'


def test_runtime_autopilot_propagates_force_note(monkeypatch):
    paths = make_agents_paths(Path('/tmp/unused'))
    leased = []

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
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
    monkeypatch.setattr(runtime_cmd, 'leases_for_agent', lambda agent, leases: [])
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
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_agent_observation_gate',
        lambda *args, **kwargs: {'awareness': {}, 'agent_view': {}, 'error': ''},
    )
    monkeypatch.setattr(
        runtime_cmd,
        'run_lease_acquire',
        lambda args: leased.append(args) or 0,
    )
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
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
        force=True,
        force_note='Reclaim the stale forced closeout before opening new scope.',
        ttl_minutes=1,
        sync_files=False,
        auto_release_idle=False,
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
    assert leased[0].task_id == 't1'
    assert leased[0].force_note == 'Reclaim the stale forced closeout before opening new scope.'


def test_runtime_autopilot_reports_start_contract_gap_without_leasing(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))
    leased = []

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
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
    monkeypatch.setattr(runtime_cmd, 'leases_for_agent', lambda agent, leases: [])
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
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_agent_observation_gate',
        lambda *args, **kwargs: {'awareness': {}, 'agent_view': {}, 'error': ''},
    )
    monkeypatch.setattr(runtime_cmd, 'run_lease_acquire', lambda args: leased.append(args) or 0)
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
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
        auto_release_idle=False,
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
    assert leased == []
    out = capsys.readouterr().out
    assert 'Autopilot Start Gate' in out
    assert 'start gaps: owner_surface, proof_closure' in out


def test_runtime_autopilot_reports_owner_wip_gate_without_leasing(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))
    leased = []

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}, 't2': {'id': 't2'}},
            leases={},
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
    monkeypatch.setattr(runtime_cmd, 'leases_for_agent', lambda agent, leases: [])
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
            'start_ready': True,
            'start_gap_fields': [],
            'start_contract': {
                'file_manifest': ['packages/t1.py'],
            },
            'owner_surface_wip': {
                'owner_surface': 'packages/demo/**',
                'wip_blocking_task_ids': ['t2'],
                'wip_cap_ready': False,
            },
            'owner_wip_blocking_task_ids': ['t2'],
            'owner_wip_ready': False,
        },
    )
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_agent_observation_gate',
        lambda *args, **kwargs: {'awareness': {}, 'agent_view': {}, 'error': ''},
    )
    monkeypatch.setattr(runtime_cmd, 'run_lease_acquire', lambda args: leased.append(args) or 0)
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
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
        auto_release_idle=False,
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
    assert leased == []
    out = capsys.readouterr().out
    assert 'Autopilot Owner WIP Gate' in out
    assert 'packages/demo/**' in out
    assert 'blocking tasks: t2' in out
    assert 'files: packages/t1.py' in out


def test_runtime_autopilot_rejects_force_without_force_note(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path)
    captured = {}

    def _fake_fail(message, code=1):  # noqa: ANN001
        captured['message'] = message
        captured['code'] = code
        return 7

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, 'fail', _fake_fail)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        max_leases=1,
        quiet=True,
        json_lines=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=True,
        ttl_minutes=1,
        sync_files=False,
        auto_release_idle=False,
        release_after_min=5,
        release_status='keep',
        auto_commit=False,
        auto_commit_plan=False,
        auto_push=False,
        git_config=None,
        json_tag='',
        max_cycles=1,
    )

    assert runtime_cmd.run_autopilot(args) == 7
    assert captured['message'] == (
        'Autopilot --force requires --force-note explaining why this break-glass lease '
        'acquisition is necessary now.'
    )


def test_runtime_autopilot_quiet_reports_claimed_coordination_context(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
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
    monkeypatch.setattr(runtime_cmd, 'leases_for_agent', lambda agent, leases: [])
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
                    'coordination_cycle': 3,
                }
            ]
        },
    )
    monkeypatch.setattr(
        runtime_cmd,
        'prioritize_focus_candidate',
        lambda candidate, **kwargs: {**candidate, 'coordination_priority_override': True},
    )
    monkeypatch.setattr(runtime_cmd, 'run_lease_acquire', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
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
        auto_release_idle=False,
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
    out = capsys.readouterr().out
    assert 'Autopilot Coordination' in out
    assert 'Claimed by' in out
    assert 'pending-observation-gap: claimed by agent-1; escalated; cycle 3' in out


def test_runtime_autopilot_quiet_reports_closeout_priority_context(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'leases_for_agent', lambda agent, leases: [])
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
    monkeypatch.setattr(runtime_cmd, 'run_lease_acquire', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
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
        auto_release_idle=False,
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
    out = capsys.readouterr().out
    assert 'Autopilot Coordination' in out
    assert 'closeout residue' in out
    assert 'Fill the missing handoff closeout contract' in out
    assert 'next: Close the proof pack.' in out
    assert 'gaps: owner_surface, proof_closure' in out
    assert 'prove: pytest tests/unit/di_effect_cli/test_agents_task_handoff.py' in out
    assert 'close: di-effect repo task-branch closeout task/t1 [--delete]' in out


def test_runtime_autopilot_quiet_reports_break_glass_priority_context(monkeypatch, capsys):
    paths = make_agents_paths(Path('/tmp/unused'))

    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda **kwargs: '')
    monkeypatch.setattr(
        runtime_cmd,
        'resolve_control_plane_snapshot',
        lambda *, paths=None, expected_paths=paths: make_control_plane_snapshot(
            paths or expected_paths,
            tasks={'t1': {'id': 't1'}},
            leases={},
        ),
    )
    monkeypatch.setattr(runtime_cmd, 'leases_for_agent', lambda agent, leases: [])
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
            'coordination_priority_kinds': ['break-glass'],
            'closeout_plan': {
                'state': 'break-glass-debt',
                'label': 'break-glass debt',
                'operator_hint': 'Close or release the active forced lease before opening new scope.',
                'next_action': '',
                'closeout_gap_fields': [],
                'proof_commands': [],
                'closeout_commands': [],
                'break_glass_note': 'Forced reclaim while the prior closeout stalled.',
            },
        },
    )
    monkeypatch.setattr(runtime_cmd, 'run_lease_acquire', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', lambda **kwargs: [])
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, leases: {'warnings': []})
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
        auto_release_idle=False,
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
    out = capsys.readouterr().out
    assert 'Autopilot Coordination' in out
    assert 'break-glass debt' in out
    assert 'Close or release the active forced lease before opening new scope.' in out
    assert 'break-glass note: Forced reclaim while the prior closeout stalled.' in out


def test_runtime_autopilot_rejects_primary_checkout(monkeypatch):
    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(monkeypatch, runtime_cmd)
    monkeypatch.setattr(
        runtime_cmd,
        '_autopilot_checkout_error',
        lambda **kwargs: 'Refusing to run autopilot from the primary checkout /repo.',
    )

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
        auto_release_idle=False,
        release_after_min=5,
        release_status='keep',
        auto_commit=False,
        auto_commit_plan=False,
        auto_push=False,
        git_config=None,
        json_tag='',
        max_cycles=1,
    )

    assert runtime_cmd.run_autopilot(args) != 0


def test_autopilot_checkout_error_uses_explicit_root_without_global_fallback(
    monkeypatch,
    tmp_path,
):
    recorded = {}

    monkeypatch.setattr(
        runtime_cmd,
        'get_paths',
        lambda: (_ for _ in ()).throw(AssertionError('unexpected get_paths fallback')),
    )
    monkeypatch.setattr(
        runtime_cmd,
        'evaluate_primary_worktree_branch',
        lambda root, *, current_root: (
            recorded.update({'root': root, 'current_root': current_root})
            or SimpleNamespace(
                primary_matches_expected=True,
                primary_is_dirty=False,
                primary_is_current=False,
                primary_worktree=SimpleNamespace(path=tmp_path, branch='dev'),
            )
        ),
    )

    assert runtime_cmd._autopilot_checkout_error(current_root=tmp_path) == ''
    assert recorded['root'] == tmp_path.resolve()
    assert recorded['current_root'] == tmp_path.resolve()


def test_runtime_autopilot_blocks_shared_checkout_session_conflict(monkeypatch, tmp_path):
    paths = make_agents_paths(tmp_path)
    captured = {}

    def _fake_fail(message, code=1):  # noqa: ANN001
        captured['message'] = message
        captured['code'] = code
        return 9

    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    patch_checkout_single_writer(
        monkeypatch,
        runtime_cmd,
        error='Checkout conflict: pid=101, pid=202.',
    )
    monkeypatch.setattr(runtime_cmd, 'fail', _fake_fail)
    monkeypatch.setattr(
        runtime_cmd,
        '_autopilot_checkout_error',
        lambda **kwargs: (_ for _ in ()).throw(AssertionError('unexpected checkout guard')),
    )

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
        auto_release_idle=False,
        release_after_min=5,
        release_status='keep',
        auto_commit=False,
        auto_commit_plan=False,
        auto_push=False,
        git_config=None,
        json_tag='',
        max_cycles=1,
    )

    assert runtime_cmd.run_autopilot(args) == 9
    assert captured['message'] == 'Checkout conflict: pid=101, pid=202.'
