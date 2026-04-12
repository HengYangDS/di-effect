"""Tests for command surfaces that expose local-vs-authority execution mode."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.diagnostics as diagnostics_cmd
import di_effect_cli.agents.commands.task_status as task_status_cmd
from tests._json import parse_json_mapping_text
from tests._json import write_json_mapping_file

# ============================================================================
# Helpers
# ============================================================================


def _make_paths(root: Path) -> SimpleNamespace:
    base_dir = root / 'agents'
    return SimpleNamespace(
        root=root,
        checkout_root=root,
        state_root=root,
        base_dir=base_dir,
        chronicle_file=root / 'var' / 'system' / 'chronicle.jsonl',
        board_file=base_dir / 'board.md',
        claims_dir=base_dir / 'claims',
        handoffs_dir=base_dir / 'handoffs',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


# ============================================================================
# Tests
# ============================================================================


def test_diagnostics_commands(monkeypatch, capsys):
    monkeypatch.setattr(diagnostics_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(diagnostics_cmd, 'build_state', lambda events: ({'t1': {'id': 't1'}}, []))
    monkeypatch.setattr(diagnostics_cmd, 'load_events', list)
    monkeypatch.setattr(diagnostics_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        diagnostics_cmd,
        'build_execution_mode',
        lambda **kwargs: {
            'mode': 'local-first-split-authority',
            'mutation_plane': 'control_plane',
            'authority_plane': 'youtrack',
            'provider_status': {'ready': False, 'control_plane_locked': True},
            'warnings': [
                'Configured authority plane is youtrack, but this CLI writes task state to the local agents runtime rooted at /tmp/agents-runtime.'
            ],
        },
    )
    monkeypatch.setattr(
        diagnostics_cmd,
        'analyze_state',
        lambda tasks, claims: {'warnings': ['w'], 'suggestions': ['s']},
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert diagnostics_cmd.run_doctor(args) == 0
    output = capsys.readouterr().out
    payload = parse_json_mapping_text(output)
    assert 'execution_mode' in payload
    assert 'warnings' in payload
    assert 'state_projection' in payload['summary']

    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        diagnostics_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't1', 'score': 1, 'reasons': [], 'stale': False},
    )
    monkeypatch.setattr(diagnostics_cmd, 'get_agent_id', lambda args: 'agent-1')
    monkeypatch.setattr(diagnostics_cmd, 'run_claim', lambda args: 0)

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=True,
        json_lines=False,
        explain=False,
        score_config=None,
        claim=True,
        force=False,
        ttl_minutes=5,
        agent='agent-1',
    )
    assert diagnostics_cmd.run_focus(args) == 0


def test_task_status_human_output(monkeypatch, tmp_path, capsys):
    paths = _make_paths(tmp_path)
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.board_file.write_text('board view', encoding='utf-8')
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(task_status_cmd, 'sync_board', lambda: None)

    args = SimpleNamespace(json=False, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    out = capsys.readouterr().out
    assert 'board view' in out


def test_task_status_json_uses_explicit_coordination_fields(monkeypatch, capsys):
    monkeypatch.setattr(task_status_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(task_status_cmd, 'load_executions', dict)
<<<<<<< HEAD
    monkeypatch.setattr(task_status_cmd, 'current_execution_for_task', lambda task_id, executions=None: {})
||||||| cdf0a5b61
=======
    monkeypatch.setattr(
        task_status_cmd, 'current_execution_for_task', lambda task_id, executions=None: {}
    )
>>>>>>> dev
    monkeypatch.setattr(task_status_cmd, 'load_events', list)
    monkeypatch.setattr(
        task_status_cmd,
        'build_execution_mode',
        lambda **kwargs: {
            'mode': 'local-first-split-authority',
            'mutation_plane': 'control_plane',
            'authority_plane': 'youtrack',
            'provider_status': {'ready': False, 'control_plane_locked': True},
            'warnings': [
                'Configured authority plane is youtrack, but this CLI writes task state to the local agents runtime rooted at /tmp/agents-runtime.'
            ],
        },
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state',
        lambda events: (
            {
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
            [],
        ),
    )
    monkeypatch.setattr(task_status_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        task_status_cmd,
        'build_coordination_state',
        lambda tasks, claims: {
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
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state_projection',
        lambda tasks, claims, events: {'task-1': {'state': 'implementing'}},
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['execution_mode']['authority_plane'] == 'youtrack'
    task_payload = payload['tasks'][0]
    assert task_payload['shared_file_owner_task_id'] == 'task-1'
    assert task_payload['commit_cadence_minutes'] == 15
    assert task_payload['recommended_lane'] == ''
    assert task_payload['kernel_compaction_frontload'] is False
    assert task_payload['compaction_required'] is False
    assert task_payload['transition_reuse_decisions'] == []
    assert task_payload['subject_ids'] == []
    assert task_payload['transition_ids'] == []
    assert sorted(task_payload) == sorted(
        [
            'claim',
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


def test_task_status_json_reads_transition_capsule_from_handoff_json(
    monkeypatch,
    tmp_path,
    capsys,
):
    paths = _make_paths(tmp_path)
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
            'rollback_hint': 'Re-claim the task before resuming.',
        },
        indent=2,
    )
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(task_status_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(task_status_cmd, 'load_executions', dict)
<<<<<<< HEAD
    monkeypatch.setattr(task_status_cmd, 'current_execution_for_task', lambda task_id, executions=None: {})
||||||| cdf0a5b61
=======
    monkeypatch.setattr(
        task_status_cmd, 'current_execution_for_task', lambda task_id, executions=None: {}
    )
>>>>>>> dev
    monkeypatch.setattr(task_status_cmd, 'load_events', list)
    monkeypatch.setattr(
        task_status_cmd,
        'build_execution_mode',
        lambda **kwargs: {
            'mode': 'local-first-split-authority',
            'mutation_plane': 'control_plane',
            'authority_plane': 'control_plane',
            'provider_status': {'ready': True, 'control_plane_locked': False},
            'warnings': [],
        },
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state',
        lambda events: (
            {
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
            [],
        ),
    )
    monkeypatch.setattr(task_status_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        task_status_cmd,
        'build_coordination_state',
        lambda tasks, claims: {'warnings': [], 'tasks': {'task-1': {}}, 'files': {}},
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state_projection',
        lambda tasks, claims, events: {'task-1': {'state': 'handoff-ready'}},
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    task_payload = payload['tasks'][0]
    assert task_payload['handoff_json_ref'] == 'agents/handoffs/task-1.json'
    assert task_payload['transition_capsule']['subject_kind'] == 'task'
    assert task_payload['transition_capsule']['subject_id'] == 'task-1'
    assert task_payload['transition_capsule']['execution_id'] == 'exec-1'
    assert task_payload['transition_capsule']['next_action'] == 'Run targeted gates.'


def test_task_status_json_prefers_state_projected_transition_capsule(monkeypatch, capsys):
    monkeypatch.setattr(task_status_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: _make_paths(Path('/tmp/unused')))
    monkeypatch.setattr(task_status_cmd, 'load_executions', dict)
    monkeypatch.setattr(task_status_cmd, 'load_events', list)
    monkeypatch.setattr(
        task_status_cmd,
        'build_execution_mode',
        lambda **kwargs: {
            'mode': 'local-first-split-authority',
            'mutation_plane': 'control_plane',
            'authority_plane': 'control_plane',
            'provider_status': {'ready': True, 'control_plane_locked': False},
            'warnings': [],
        },
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state',
        lambda events: (
            {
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
            [],
        ),
    )
    monkeypatch.setattr(task_status_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        task_status_cmd,
        'build_coordination_state',
        lambda tasks, claims: {'warnings': [], 'tasks': {'task-1': {}}, 'files': {}},
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state_projection',
        lambda tasks, claims, events: {'task-1': {'state': 'handoff-ready'}},
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    task_payload = payload['tasks'][0]
    assert task_payload['transition_capsule']['subject_id'] == 'task-1'
    assert task_payload['transition_capsule']['execution_id'] == 'exec-1'
    assert task_payload['transition_capsule']['next_action'] == 'Use projected capsule.'


def test_task_status_json_prefers_execution_registry_transition_capsule(monkeypatch, capsys):
    monkeypatch.setattr(task_status_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: _make_paths(Path('/tmp/unused')))
    monkeypatch.setattr(task_status_cmd, 'load_executions', lambda: {'exec-1': {}})
    monkeypatch.setattr(task_status_cmd, 'load_events', list)
    monkeypatch.setattr(
        task_status_cmd,
        'build_execution_mode',
        lambda **kwargs: {
            'mode': 'local-first-split-authority',
            'mutation_plane': 'control_plane',
            'authority_plane': 'control_plane',
            'provider_status': {'ready': True, 'control_plane_locked': False},
            'warnings': [],
        },
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state',
        lambda events: (
            {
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
            [],
        ),
    )
    monkeypatch.setattr(
        task_status_cmd,
        'current_execution_for_task',
        lambda task_id, executions=None: {
            'task_id': task_id,
            'execution_id': 'exec-1',
            'disposition': 'handoff',
            'transition_capsule': {
                'subject_kind': 'task',
                'subject_id': task_id,
                'execution_id': 'exec-1',
                'execution_disposition': 'handoff',
                'next_action': 'Resume from execution registry.',
            },
        },
    )
    monkeypatch.setattr(task_status_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        task_status_cmd,
        'build_coordination_state',
        lambda tasks, claims: {'warnings': [], 'tasks': {'task-1': {}}, 'files': {}},
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state_projection',
        lambda tasks, claims, events: {'task-1': {'state': 'handoff-ready'}},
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
    monkeypatch.setattr(task_status_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(task_status_cmd, 'get_paths', lambda: _make_paths(Path('/tmp/unused')))
    monkeypatch.setattr(task_status_cmd, 'load_executions', lambda: {'exec-1': {}})
    monkeypatch.setattr(task_status_cmd, 'load_events', list)
    monkeypatch.setattr(
        task_status_cmd,
        'build_execution_mode',
        lambda **kwargs: {
            'mode': 'local-first-split-authority',
            'mutation_plane': 'control_plane',
            'authority_plane': 'control_plane',
            'provider_status': {'ready': True, 'control_plane_locked': False},
            'warnings': [],
        },
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state',
        lambda events: (
            {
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
            [],
        ),
    )
    monkeypatch.setattr(
        task_status_cmd,
        'current_execution_for_task',
        lambda task_id, executions=None: {
            'task_id': task_id,
            'execution_id': 'exec-1',
            'disposition': 'handoff',
            'transition_capsule': {
                'subject_kind': 'task',
                'subject_id': task_id,
                'execution_id': 'exec-1',
                'execution_disposition': 'handoff',
                'updated': '2026-03-01T03:00:00Z',
                'next_action': 'Use capsule truth.',
            },
        },
    )
    monkeypatch.setattr(task_status_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        task_status_cmd,
        'build_coordination_state',
        lambda tasks, claims: {'warnings': [], 'tasks': {'task-1': {}}, 'files': {}},
    )
    monkeypatch.setattr(
        task_status_cmd,
        'build_state_projection',
        lambda tasks, claims, events: {'task-1': {'state': 'handoff-ready'}},
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert task_status_cmd.run_status(args) == 0
    payload = parse_json_mapping_text(capsys.readouterr().out)
    task_payload = payload['tasks'][0]
    assert task_payload['transition_capsule']['execution_id'] == 'exec-1'
    assert task_payload['transition_capsule']['next_action'] == 'Use capsule truth.'
    assert task_payload['transition_capsule']['updated'] == '2026-03-01T03:00:00Z'


def test_diagnostics_focus_human(monkeypatch, capsys):
    monkeypatch.setattr(diagnostics_cmd, 'build_state', lambda events: ({'t1': {'id': 't1'}}, []))
    monkeypatch.setattr(diagnostics_cmd, 'load_events', list)
    monkeypatch.setattr(diagnostics_cmd, 'load_claims', dict)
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
        claim=False,
        force=False,
        ttl_minutes=5,
        agent='agent-1',
    )
    assert diagnostics_cmd.run_focus(args) == 0
    out = capsys.readouterr().out
    assert 'Recommended' in out
    assert 'Recommended Task' in out
    assert 'Reasons' in out
    assert 'r1' in out


def test_diagnostics_doctor_human(monkeypatch, capsys):
    monkeypatch.setattr(diagnostics_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(diagnostics_cmd, 'load_events', list)
    monkeypatch.setattr(
        diagnostics_cmd,
        'build_execution_mode',
        lambda **kwargs: {
            'mode': 'local-first-split-authority',
            'mutation_plane': 'control_plane',
            'authority_plane': 'youtrack',
            'provider_status': {'ready': False, 'control_plane_locked': True},
            'warnings': [
                'Configured authority plane is youtrack, but this CLI writes task state to the local agents runtime rooted at /tmp/agents-runtime.'
            ],
        },
    )
    monkeypatch.setattr(
        diagnostics_cmd,
        'build_state',
        lambda events: ({'t1': {'id': 't1', 'status': 'now'}}, []),
    )
    monkeypatch.setattr(diagnostics_cmd, 'load_claims', dict)
    monkeypatch.setattr(diagnostics_cmd, 'build_state_projection', lambda tasks, claims, events: {})
    monkeypatch.setattr(diagnostics_cmd, 'state_projection_counts', lambda projection: {'ready': 1})
    monkeypatch.setattr(
        diagnostics_cmd, 'state_projection_warnings', lambda tasks, projection: ['p1']
    )
    monkeypatch.setattr(
        diagnostics_cmd,
        'analyze_state',
        lambda tasks, claims: {'warnings': ['w1'], 'suggestions': ['s1']},
    )

    args = SimpleNamespace(json=False, json_lines=False)

    assert diagnostics_cmd.run_doctor(args) == 0
    out = capsys.readouterr().out
    assert 'Control Plane Diagnostics' in out
    assert 'Execution Mode' in out
    assert 'Warnings' in out
    assert 'w1' in out
    assert 'p1' in out
