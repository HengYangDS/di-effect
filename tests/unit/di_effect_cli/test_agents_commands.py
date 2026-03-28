"""Tests for di_effect_cli.agents command helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.claims as claims_cmd
import di_effect_cli.agents.commands.commit.command as commit_cmd
import di_effect_cli.agents.commands.commit.plan as commit_plan
import di_effect_cli.agents.commands.commit.staging as commit_staging
import di_effect_cli.agents.commands.diagnostics as diagnostics_cmd
import di_effect_cli.agents.commands.runtime as runtime_cmd
import di_effect_cli.agents.commands.tasks as tasks_cmd
import di_effect_cli.agents.commands.validators as validators
import di_effect_cli.agents.core.constants as constants
import di_effect_cli.agents.core.time as time_mod

# ============================================================================
# Helpers
# ============================================================================


def _make_paths(root: Path) -> SimpleNamespace:
    base_dir = root / 'agents'
    return SimpleNamespace(
        root=root,
        base_dir=base_dir,
        events_file=base_dir / 'events.log',
        board_file=base_dir / 'board.md',
        claims_dir=base_dir / 'claims',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


# ============================================================================
# Tests
# ============================================================================


def test_validators():
    assert validators.status_option('now') == 'now'
    assert validators.priority_option(constants.PRIORITY_MIN) == constants.PRIORITY_MIN
    assert validators.commit_cadence_minutes_option(15) == 15
    assert validators.risk_budget_option('medium') == 'medium'
    assert validators.release_status_option('keep') == 'keep'
    assert validators.branch_strategy_option('') == ''

    try:
        validators.status_option('bad')
        assert False, 'Expected BadParameter'
    except Exception as exc:
        assert exc.__class__.__name__ == 'BadParameter'

    try:
        validators.priority_option(constants.PRIORITY_MAX + 1)
        assert False, 'Expected BadParameter'
    except Exception as exc:
        assert exc.__class__.__name__ == 'BadParameter'

    try:
        validators.commit_cadence_minutes_option(0)
        assert False, 'Expected BadParameter'
    except Exception as exc:
        assert exc.__class__.__name__ == 'BadParameter'

    try:
        validators.risk_budget_option('extreme')
        assert False, 'Expected BadParameter'
    except Exception as exc:
        assert exc.__class__.__name__ == 'BadParameter'


def test_task_commands(monkeypatch):
    recorded = {}

    def record_event(event):
        recorded.setdefault('events', []).append(event)

    monkeypatch.setattr(tasks_cmd, 'append_event', record_event)
    monkeypatch.setattr(tasks_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(tasks_cmd, 'build_state', lambda events: ({}, []))
    monkeypatch.setattr(tasks_cmd, 'load_events', list)
    monkeypatch.setattr(tasks_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(tasks_cmd, 'git_status_files', lambda: ['a.py'])

    args = SimpleNamespace(
        task_id='task-1',
        title='Title',
        status='next',
        scope='scope',
        goal='Deliver a safe change',
        acceptance=['Tests pass', 'Policy passes'],
        risk_budget='medium',
        responsible_agent_id='agent-1',
        shared_files='a.py',
        shared_file_owner_task_id='task-1',
        commit_cadence_minutes=30,
        priority=1,
        files='a.py',
        files_from_git=False,
        agent='agent-1',
    )
    assert tasks_cmd.run_task_add(args) == 0
    assert recorded['events']
    add_event = recorded['events'][0]
    assert add_event['goal'] == 'Deliver a safe change'
    assert add_event['risk_budget'] == 'medium'
    assert add_event['responsible_agent_id'] == 'agent-1'
    assert add_event['acceptance'] == ['Tests pass', 'Policy passes']
    assert add_event['shared_files'] == ['a.py']
    assert add_event['shared_file_owner_task_id'] == 'task-1'
    assert add_event['commit_cadence_minutes'] == 30

    monkeypatch.setattr(tasks_cmd, 'task_exists', lambda _task: True)
    args = SimpleNamespace(
        task_id='task-1',
        title='New',
        scope='scope',
        priority=2,
        files='b.py',
        files_from_git=True,
        agent='agent-1',
    )
    assert tasks_cmd.run_task_update(args) == 0

    args = SimpleNamespace(task_id='task-1', status='done', reason='', agent='agent-1')
    assert tasks_cmd.run_move(args) == 0

    monkeypatch.setattr(
        tasks_cmd,
        'build_state',
        lambda events: ({'task-1': {'files': ['a.py']}}, []),
    )
    monkeypatch.setattr(
        tasks_cmd,
        'load_claims',
        lambda: {'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False}},
    )
    args = SimpleNamespace(
        agent='agent-1',
        task_id='task-1',
        all=False,
        files='b.py',
        from_git=False,
        force=False,
        quiet=True,
    )
    assert tasks_cmd.run_files(args) == 0


def test_task_add_requires_contract_fields(monkeypatch):
    monkeypatch.setattr(tasks_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(tasks_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(tasks_cmd, 'build_state', lambda events: ({}, []))
    monkeypatch.setattr(tasks_cmd, 'load_events', list)
    monkeypatch.setattr(tasks_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        title='Title',
        status='next',
        scope='scope',
        priority=1,
        files='a.py',
        files_from_git=False,
        goal='',
        acceptance=[],
        risk_budget='',
        responsible_agent_id='',
        agent='agent-1',
    )
    assert tasks_cmd.run_task_add(args) != 0


def test_claim_commands(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: None)
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', lambda event: None)

    claim_path = paths.claims_dir / 'task-1.lock'
    claim_path.write_text(
        json.dumps({'task_id': 'task-1', 'agent': 'agent-x', 'ttl_minutes': 1}),
        encoding='utf-8',
    )
    assert claims_cmd.claim_task('task-1', 'agent-1', 1, False) == 1

    claim_path.unlink()
    assert claims_cmd.claim_task('task-1', 'agent-1', 1, False) == 0

    assert claims_cmd.release_task('task-1', 'agent-1', 'done') == 0

    monkeypatch.setattr(claims_cmd, 'task_exists', lambda _task: True)
    monkeypatch.setattr(claims_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(claims_cmd, 'git_status_files', lambda: ['a.py'])
    args = SimpleNamespace(
        task_id='task-1', ttl_min=5, force=False, agent='agent-1', sync_files=True
    )
    assert claims_cmd.run_claim(args) == 0

    args = SimpleNamespace(task_id='task-1', status='next', agent='agent-1')
    assert claims_cmd.run_release(args) == 0

    args = SimpleNamespace(task_id=None, message='note', agent='agent-1')
    assert claims_cmd.run_note(args) == 0


def test_claim_sync_no_git_status_files_human(monkeypatch, capsys):
    monkeypatch.setattr(claims_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(claims_cmd, 'task_exists', lambda _task: True)
    monkeypatch.setattr(claims_cmd, 'claim_task', lambda *args, **kwargs: 0)
    monkeypatch.setattr(claims_cmd, 'git_status_files', list)

    args = SimpleNamespace(
        task_id='task-1', ttl_min=5, force=False, agent='agent-1', sync_files=True
    )
    assert claims_cmd.run_claim(args) == 0
    out = capsys.readouterr().out
    assert 'Claim Sync' in out
    assert 'task-1' in out
    assert 'No git status files found for sync.' in out


def test_diagnostics_commands(monkeypatch, capsys):
    monkeypatch.setattr(diagnostics_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(diagnostics_cmd, 'build_state', lambda events: ({'t1': {'id': 't1'}}, []))
    monkeypatch.setattr(diagnostics_cmd, 'load_events', list)
    monkeypatch.setattr(diagnostics_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        diagnostics_cmd,
        'analyze_state',
        lambda tasks, claims: {'warnings': ['w'], 'suggestions': ['s']},
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert diagnostics_cmd.run_doctor(args) == 0
    output = capsys.readouterr().out
    payload = json.loads(output)
    assert 'warnings' in payload
    assert 'state_projection' in payload['summary']

    monkeypatch.setattr(diagnostics_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(
        diagnostics_cmd,
        'select_candidate',
        lambda *args, **kwargs: {'task_id': 't1', 'score': 1, 'reasons': [], 'stale': False},
    )
    monkeypatch.setattr(diagnostics_cmd, 'get_agent_id', lambda args: 'agent-1')
    monkeypatch.setattr(diagnostics_cmd, 'claim_task', lambda *args, **kwargs: 0)

    args = SimpleNamespace(
        include_stale=False,
        avoid_overlap=False,
        json=True,
        json_lines=False,
        explain=False,
        score_config=None,
        claim=True,
        force=False,
        ttl_min=5,
        agent='agent-1',
    )
    assert diagnostics_cmd.run_focus(args) == 0


def test_commit_command_plan(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(commit_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)
    monkeypatch.setattr(commit_cmd, 'git_current_branch', lambda: 'main')
    monkeypatch.setattr(commit_cmd, 'git_checkout_branch', lambda branch: True)
    monkeypatch.setattr(commit_plan, 'git_diff_numstat', lambda paths: {'a.py': (1, 0)})
    monkeypatch.setattr(commit_plan, 'git_count_file_lines', lambda path: 1)

    class DummyLock:
        def __init__(self, _path):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(commit_cmd, 'FileLock', DummyLock)

    monkeypatch.setattr(
        commit_cmd,
        'load_git_config',
        lambda _path: {
            'enabled': True,
            'auto_commit': True,
            'branch_strategy': 'agent',
            'branch_prefix': 'agents',
            'commit_message_template': '{task_id}: {title}',
            'require_claim': True,
            'require_clean': False,
            'require_index_clean': True,
            'allow_untracked': True,
            'max_files': 0,
            'max_lines': 0,
            'sync_files_on_commit': False,
            'pre_commit_commands': [],
            'push': False,
        },
    )

    monkeypatch.setattr(commit_cmd, 'load_events', list)
    monkeypatch.setattr(
        commit_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'id': 'task-1',
                    'title': 'Title',
                    'status': 'now',
                    'scope': '',
                    'priority': 1,
                    'files': ['a.py', 'b.py'],
                }
            },
            [],
        ),
    )
    monkeypatch.setattr(
        commit_cmd,
        'load_claims',
        lambda: {'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False}},
    )
    monkeypatch.setattr(commit_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        commit_plan,
        'git_status_entries',
        lambda: [{'path': 'a.py', 'untracked': False, 'rename_from': None}],
    )

    args = SimpleNamespace(
        agent='agent-1',
        task_id='',
        message='',
        message_template='',
        git_config=None,
        branch_strategy='',
        branch_prefix='',
        push=None,
        remote='',
        dry_run=False,
        plan=True,
        json=True,
        json_lines=False,
        error_only=False,
        json_tag='',
        quiet=True,
        require_enabled=False,
    )
    assert commit_cmd.run_commit(args) == 0


def test_runtime_pulse_and_watch(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.board_file.write_text('board', encoding='utf-8')
    monkeypatch.setattr(runtime_cmd, 'get_paths', lambda: paths)

    monkeypatch.setattr(runtime_cmd, 'write_agent_heartbeat', lambda agent_id: None)
    monkeypatch.setattr(
        runtime_cmd,
        'load_claims',
        lambda: {'t1': {'task_id': 't1', 'agent': 'agent-1', 'path': tmp_path / 'c.lock'}},
    )
    monkeypatch.setattr(runtime_cmd, 'touch_claim_file', lambda path: None)
    monkeypatch.setattr(runtime_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(runtime_cmd, 'sync_board', lambda: None)

    assert runtime_cmd._pulse_agent('agent-1', silent=False, quiet=True) == 0

    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'run_doctor', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_focus', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'build_state', lambda events: ({'t1': {'id': 't1'}}, []))
    monkeypatch.setattr(runtime_cmd, 'load_events', list)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, claims: {'warnings': ['w']})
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
        focus_claim=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_min=1,
        max_cycles=1,
    )
    assert runtime_cmd.run_watch(args) == 0


def test_runtime_watch_quiet_warnings(monkeypatch, capsys):
    monkeypatch.setattr(runtime_cmd, 'build_state', lambda events: ({'t1': {'id': 't1'}}, []))
    monkeypatch.setattr(runtime_cmd, 'load_events', list)
    monkeypatch.setattr(runtime_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        runtime_cmd, 'analyze_state', lambda tasks, claims: {'warnings': ['w1', 'w2']}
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
        focus_claim=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_min=1,
        max_cycles=1,
    )
    assert runtime_cmd.run_watch(args) == 0
    out = capsys.readouterr().out
    assert 'Watch Warnings' in out
    assert 'w1' in out
    assert 'w2' in out


def test_runtime_pulse_no_claims_human(monkeypatch, capsys):
    monkeypatch.setattr(runtime_cmd, 'write_agent_heartbeat', lambda agent_id: None)
    monkeypatch.setattr(runtime_cmd, 'load_claims', dict)
    monkeypatch.setattr(runtime_cmd, 'sync_board', lambda: None)

    assert runtime_cmd._pulse_agent('agent-1', silent=False, quiet=False) == 0
    out = capsys.readouterr().out
    assert 'Agent Pulse' in out
    assert 'agent-1' in out
    assert 'No claims found.' in out


def test_task_files_multiple_claims(monkeypatch):
    monkeypatch.setattr(tasks_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(tasks_cmd, 'build_state', lambda events: ({'t1': {}, 't2': {}}, []))
    monkeypatch.setattr(tasks_cmd, 'load_events', list)
    monkeypatch.setattr(
        tasks_cmd,
        'load_claims',
        lambda: {
            't1': {'task_id': 't1', 'agent': 'agent-1', 'stale': False},
            't2': {'task_id': 't2', 'agent': 'agent-1', 'stale': False},
        },
    )
    args = SimpleNamespace(
        agent='agent-1',
        task_id=None,
        all=False,
        files='',
        from_git=False,
        force=False,
        quiet=True,
    )
    assert tasks_cmd.run_files(args) != 0


def test_task_files_human_output(monkeypatch, capsys):
    monkeypatch.setattr(tasks_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        tasks_cmd,
        'build_state',
        lambda events: ({'task-1': {'id': 'task-1', 'files': ['a.py']}}, []),
    )
    monkeypatch.setattr(tasks_cmd, 'load_events', list)
    monkeypatch.setattr(
        tasks_cmd,
        'load_claims',
        lambda: {'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False}},
    )
    monkeypatch.setattr(tasks_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(tasks_cmd, 'sync_board', lambda: None)

    args = SimpleNamespace(
        agent='agent-1',
        task_id='task-1',
        all=False,
        files='b.py',
        from_git=False,
        force=False,
        quiet=False,
    )
    assert tasks_cmd.run_files(args) == 0
    out = capsys.readouterr().out
    assert 'Task Files Updated' in out
    assert 'Tasks updated' in out
    assert 'task-1' in out


def test_task_status_human_output(monkeypatch, tmp_path, capsys):
    paths = _make_paths(tmp_path)
    paths.base_dir.mkdir(parents=True, exist_ok=True)
    paths.board_file.write_text('board view', encoding='utf-8')
    monkeypatch.setattr(tasks_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(tasks_cmd, 'sync_board', lambda: None)

    args = SimpleNamespace(json=False, json_lines=False)
    assert tasks_cmd.run_status(args) == 0
    out = capsys.readouterr().out
    assert 'board view' in out


def test_task_status_json_uses_explicit_coordination_fields(monkeypatch, capsys):
    monkeypatch.setattr(tasks_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(tasks_cmd, 'load_events', list)
    monkeypatch.setattr(
        tasks_cmd,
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
    monkeypatch.setattr(tasks_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        tasks_cmd,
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
        tasks_cmd,
        'build_state_projection',
        lambda tasks, claims, events: {'task-1': {'state': 'implementing'}},
    )

    args = SimpleNamespace(json=True, json_lines=False)
    assert tasks_cmd.run_status(args) == 0
    payload = json.loads(capsys.readouterr().out)
    task_payload = payload['tasks'][0]
    assert task_payload['shared_file_owner_task_id'] == 'task-1'
    assert task_payload['commit_cadence_minutes'] == 15
    assert sorted(task_payload) == sorted(
        [
            'claim',
            'commit_cadence_minutes',
            'coordination',
            'files',
            'last_commit_ts',
            'last_push_ts',
            'priority',
            'push_pending',
            'scope',
            'responsible_agent_id',
            'shared_file_owner_task_id',
            'shared_files',
            'state_projection',
            'status',
            'task_id',
            'title',
        ]
    )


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
        ttl_min=5,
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
    monkeypatch.setattr(diagnostics_cmd, 'build_state', lambda events: ({'t1': {'id': 't1'}}, []))
    monkeypatch.setattr(diagnostics_cmd, 'load_events', list)
    monkeypatch.setattr(diagnostics_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        diagnostics_cmd,
        'analyze_state',
        lambda tasks, claims: {'warnings': ['w1'], 'suggestions': ['s1']},
    )

    args = SimpleNamespace(json=False, json_lines=False)
    assert diagnostics_cmd.run_doctor(args) == 0
    out = capsys.readouterr().out
    assert 'Control Plane Diagnostics' in out
    assert 'Summary' in out
    assert 'Warnings' in out
    assert 'Suggestions' in out
    assert 'w1' in out
    assert 's1' in out


def test_commit_command_plan_human(monkeypatch, tmp_path, capsys):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(commit_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)
    monkeypatch.setattr(commit_cmd, 'git_current_branch', lambda: 'main')
    monkeypatch.setattr(commit_cmd, 'git_checkout_branch', lambda branch: True)
    monkeypatch.setattr(commit_plan, 'git_diff_numstat', lambda paths: {'a.py': (1, 0)})
    monkeypatch.setattr(commit_plan, 'git_count_file_lines', lambda path: 1)

    class DummyLock:
        def __init__(self, _path):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(commit_cmd, 'FileLock', DummyLock)
    monkeypatch.setattr(
        commit_cmd,
        'load_git_config',
        lambda _path: {
            'enabled': True,
            'auto_commit': True,
            'branch_strategy': 'agent',
            'branch_prefix': 'agents',
            'commit_message_template': '{task_id}: {title}',
            'require_claim': True,
            'require_clean': False,
            'require_index_clean': True,
            'allow_untracked': True,
            'max_files': 0,
            'max_lines': 0,
            'sync_files_on_commit': False,
            'pre_commit_commands': [],
            'push': False,
        },
    )
    monkeypatch.setattr(commit_cmd, 'load_events', list)
    monkeypatch.setattr(
        commit_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'id': 'task-1',
                    'title': 'Title',
                    'status': 'now',
                    'scope': '',
                    'priority': 1,
                    'files': ['a.py', 'b.py'],
                }
            },
            [],
        ),
    )
    monkeypatch.setattr(
        commit_cmd,
        'load_claims',
        lambda: {'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False}},
    )
    monkeypatch.setattr(commit_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        commit_plan,
        'git_status_entries',
        lambda: [{'path': 'a.py', 'untracked': False, 'rename_from': None}],
    )

    args = SimpleNamespace(
        agent='agent-1',
        task_id='',
        message='',
        message_template='',
        git_config=None,
        branch_strategy='',
        branch_prefix='',
        push=None,
        remote='',
        dry_run=False,
        plan=True,
        json=False,
        json_lines=False,
        error_only=False,
        json_tag='',
        quiet=False,
        require_enabled=False,
    )
    assert commit_cmd.run_commit(args) == 0
    out = capsys.readouterr().out
    assert 'Commit Plan' in out
    assert 'Summary' in out
    assert 'Files' in out
    assert 'Commit Message' in out


def test_commit_command_execute(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)

    events = []
    monkeypatch.setattr(commit_cmd, 'append_event', events.append)

    class DummyLock:
        def __init__(self, _path):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(commit_cmd, 'FileLock', DummyLock)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)

    monkeypatch.setattr(
        commit_cmd,
        'load_git_config',
        lambda _path: {
            'enabled': True,
            'auto_commit': True,
            'branch_strategy': 'none',
            'branch_prefix': 'agents',
            'commit_message_template': '{task_id}: {title}',
            'require_claim': True,
            'require_clean': False,
            'require_index_clean': True,
            'allow_untracked': True,
            'max_files': 0,
            'max_lines': 0,
            'sync_files_on_commit': True,
            'pre_commit_commands': [],
            'push': True,
            'remote': 'origin',
        },
    )
    monkeypatch.setattr(commit_cmd, 'load_events', list)
    monkeypatch.setattr(
        commit_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'id': 'task-1',
                    'title': 'Title',
                    'status': 'now',
                    'scope': '',
                    'priority': 1,
                    'files': ['a.py', 'b.py'],
                }
            },
            [],
        ),
    )
    monkeypatch.setattr(
        commit_cmd,
        'load_claims',
        lambda: {'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False}},
    )
    monkeypatch.setattr(commit_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        commit_plan,
        'git_status_entries',
        lambda: [
            {'path': 'a.py', 'untracked': False, 'rename_from': None},
            {'path': 'b.py', 'untracked': False, 'rename_from': None},
        ],
    )
    monkeypatch.setattr(
        commit_plan, 'git_diff_numstat', lambda paths: {'a.py': (1, 0), 'b.py': (2, 1)}
    )
    monkeypatch.setattr(commit_plan, 'git_count_file_lines', lambda path: 1)

    class DummyResult:
        def __init__(self, returncode=0, stdout='', stderr=''):
            self.returncode = returncode
            self.stdout = stdout
            self.stderr = stderr

    def fake_git_run(args):
        if args and args[0] == 'commit':
            return DummyResult(stdout='commit')
        if args[:2] == ['rev-parse', 'HEAD']:
            return DummyResult(stdout='abcd1234\n')
        if args[:2] == ['push', 'origin']:
            return DummyResult(stdout='push')
        return DummyResult(stdout='ok')

    monkeypatch.setattr(commit_cmd, 'git_run', fake_git_run)
    monkeypatch.setattr(commit_staging, 'git_run', fake_git_run)

    args = SimpleNamespace(
        agent='agent-1',
        task_id='',
        message='',
        message_template='',
        git_config=None,
        branch_strategy='',
        branch_prefix='',
        push=True,
        remote='',
        dry_run=False,
        plan=False,
        json=False,
        json_lines=False,
        error_only=False,
        json_tag='',
        quiet=True,
        require_enabled=False,
    )
    assert commit_cmd.run_commit(args) == 0
    assert any(event.get('type') == 'note' for event in events)


def test_commit_command_executes_pre_commit_commands_in_order(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(commit_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)

    class DummyLock:
        def __init__(self, _path):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    class DummyResult:
        def __init__(self, returncode=0, stdout='', stderr=''):
            self.returncode = returncode
            self.stdout = stdout
            self.stderr = stderr

    calls = []

    def fake_run_command(command, cwd, check=False):  # noqa: ANN001
        _ = cwd
        _ = check
        calls.append(list(command))
        return DummyResult(returncode=0)

    def fake_git_run(args):
        if args and args[0] == 'commit':
            return DummyResult(stdout='commit')
        if args[:2] == ['rev-parse', 'HEAD']:
            return DummyResult(stdout='abcd1234\n')
        return DummyResult(stdout='ok')

    monkeypatch.setattr(commit_cmd, 'FileLock', DummyLock)
    monkeypatch.setattr(
        commit_cmd,
        'load_git_config',
        lambda _path: {
            'enabled': True,
            'auto_commit': True,
            'branch_strategy': 'none',
            'branch_prefix': 'agents',
            'commit_message_template': '{task_id}: {title}',
            'require_claim': True,
            'require_clean': False,
            'require_index_clean': True,
            'allow_untracked': True,
            'max_files': 0,
            'max_lines': 0,
            'sync_files_on_commit': False,
            'pre_commit_commands': [
                (
                    'python -m scripts.run.run_universal_gate '
                    '--stage commit --execute --source agent_profile_interactive'
                ),
                'python -m scripts.checks.check_module_layout --changed-only',
            ],
            'push': False,
            'remote': 'origin',
        },
    )
    monkeypatch.setattr(commit_cmd, 'load_events', list)
    monkeypatch.setattr(
        commit_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'id': 'task-1',
                    'title': 'Title',
                    'status': 'now',
                    'scope': '',
                    'priority': 1,
                    'files': ['a.py'],
                }
            },
            [],
        ),
    )
    monkeypatch.setattr(
        commit_cmd,
        'load_claims',
        lambda: {'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False}},
    )
    monkeypatch.setattr(commit_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        commit_cmd,
        'build_commit_plan',
        lambda *args, **kwargs: ({'candidates': ['a.py'], 'total_lines': 1}, ''),
    )
    monkeypatch.setattr(commit_cmd, 'run_command', fake_run_command)
    monkeypatch.setattr(commit_cmd, 'stage_files', lambda candidates: (True, ''))
    monkeypatch.setattr(commit_cmd, 'git_run', fake_git_run)

    args = SimpleNamespace(
        agent='agent-1',
        task_id='task-1',
        message='',
        message_template='',
        git_config=None,
        branch_strategy='',
        branch_prefix='',
        push=None,
        remote='',
        dry_run=False,
        plan=False,
        json=False,
        json_lines=False,
        error_only=False,
        json_tag='',
        quiet=True,
        require_enabled=False,
    )

    assert commit_cmd.run_commit(args) == 0
    assert calls == [
        [
            'python',
            '-m',
            'scripts.run.run_universal_gate',
            '--stage',
            'commit',
            '--execute',
            '--source',
            'agent_profile_interactive',
        ],
        [
            'python',
            '-m',
            'scripts.checks.check_module_layout',
            '--changed-only',
        ],
    ]


def test_commit_command_rejects_non_owner_shared_file(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(commit_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)

    class DummyLock:
        def __init__(self, _path):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(commit_cmd, 'FileLock', DummyLock)
    monkeypatch.setattr(
        commit_cmd,
        'load_git_config',
        lambda _path: {
            'enabled': True,
            'auto_commit': True,
            'branch_strategy': 'none',
            'branch_prefix': 'task',
            'commit_message_template': '{task_id}: {title}',
            'require_claim': True,
            'require_clean': False,
            'require_index_clean': True,
            'allow_untracked': True,
            'max_files': 0,
            'max_lines': 0,
            'sync_files_on_commit': False,
            'pre_commit_commands': [],
            'push': False,
        },
    )
    monkeypatch.setattr(commit_cmd, 'load_events', list)
    monkeypatch.setattr(
        commit_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'id': 'task-1',
                    'title': 'Owner observer',
                    'status': 'now',
                    'scope': '',
                    'priority': 1,
                    'files': ['shared.py'],
                    'shared_files': ['shared.py'],
                    'shared_file_owner_task_id': 'task-2',
                },
                'task-2': {
                    'id': 'task-2',
                    'title': 'Owner',
                    'status': 'now',
                    'scope': '',
                    'priority': 1,
                    'files': ['shared.py'],
                    'shared_files': ['shared.py'],
                    'shared_file_owner_task_id': 'task-2',
                },
            },
            [],
        ),
    )
    monkeypatch.setattr(
        commit_cmd,
        'load_claims',
        lambda: {
            'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False},
            'task-2': {'task_id': 'task-2', 'agent': 'agent-2', 'stale': False},
        },
    )
    monkeypatch.setattr(commit_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        commit_plan,
        'git_status_entries',
        lambda: [{'path': 'shared.py', 'untracked': False, 'rename_from': None}],
    )

    args = SimpleNamespace(
        agent='agent-1',
        task_id='task-1',
        message='',
        message_template='',
        git_config=None,
        branch_strategy='',
        branch_prefix='',
        push=None,
        remote='',
        dry_run=False,
        plan=True,
        json=False,
        json_lines=False,
        error_only=False,
        json_tag='',
        quiet=False,
        require_enabled=False,
    )
    assert commit_cmd.run_commit(args) != 0


def test_commit_command_blocks_shared_worktree_branch_switch(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(commit_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)
    monkeypatch.setattr(commit_cmd, 'git_current_branch', lambda: 'main')
    called = {'checkout': False}

    def fake_checkout(_branch):
        called['checkout'] = True
        return True

    monkeypatch.setattr(commit_cmd, 'git_checkout_branch', fake_checkout)
    monkeypatch.setattr(commit_plan, 'git_diff_numstat', lambda paths: {'a.py': (1, 0)})
    monkeypatch.setattr(commit_plan, 'git_count_file_lines', lambda path: 1)

    class DummyLock:
        def __init__(self, _path):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(commit_cmd, 'FileLock', DummyLock)
    monkeypatch.setattr(
        commit_cmd,
        'load_git_config',
        lambda _path: {
            'enabled': True,
            'auto_commit': True,
            'branch_strategy': 'task',
            'branch_prefix': 'task',
            'commit_message_template': '{task_id}: {title}',
            'require_claim': True,
            'require_clean': False,
            'require_index_clean': True,
            'allow_untracked': True,
            'max_files': 0,
            'max_lines': 0,
            'sync_files_on_commit': False,
            'pre_commit_commands': [],
            'push': False,
            'protect_shared_worktree_branch_switch': True,
        },
    )
    monkeypatch.setattr(commit_cmd, 'load_events', list)
    monkeypatch.setattr(
        commit_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': '',
                    'priority': 1,
                    'files': ['a.py'],
                },
                'task-2': {
                    'id': 'task-2',
                    'title': 'Task 2',
                    'status': 'now',
                    'scope': '',
                    'priority': 1,
                    'files': ['b.py'],
                },
            },
            [],
        ),
    )
    monkeypatch.setattr(
        commit_cmd,
        'load_claims',
        lambda: {
            'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False},
            'task-2': {'task_id': 'task-2', 'agent': 'agent-2', 'stale': False},
        },
    )
    monkeypatch.setattr(commit_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        commit_plan,
        'git_status_entries',
        lambda: [{'path': 'a.py', 'untracked': False, 'rename_from': None}],
    )

    args = SimpleNamespace(
        agent='agent-1',
        task_id='task-1',
        message='',
        message_template='',
        git_config=None,
        branch_strategy='',
        branch_prefix='',
        push=None,
        remote='',
        dry_run=False,
        plan=True,
        json=False,
        json_lines=False,
        error_only=False,
        json_tag='',
        quiet=False,
        require_enabled=False,
    )
    assert commit_cmd.run_commit(args) != 0
    assert called['checkout'] is False


def test_commit_command_defers_push_on_recent_foreign_push(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)

    events = []
    monkeypatch.setattr(commit_cmd, 'append_event', events.append)

    class DummyLock:
        def __init__(self, _path):
            pass

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(commit_cmd, 'FileLock', DummyLock)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)
    monkeypatch.setattr(
        commit_cmd,
        'load_git_config',
        lambda _path: {
            'enabled': True,
            'auto_commit': True,
            'branch_strategy': 'none',
            'branch_prefix': 'task',
            'commit_message_template': '{task_id}: {title}',
            'require_claim': True,
            'require_clean': False,
            'require_index_clean': True,
            'allow_untracked': True,
            'max_files': 0,
            'max_lines': 0,
            'sync_files_on_commit': False,
            'pre_commit_commands': [],
            'push': True,
            'remote': 'origin',
            'push_cooldown_seconds': 3600,
        },
    )
    monkeypatch.setattr(
        commit_cmd,
        'load_events',
        lambda: [
            {
                'type': 'note',
                'task_id': 'task-2',
                'agent': 'agent-2',
                'ts': time_mod.now_ts(),
                'message': 'push origin',
            }
        ],
    )
    monkeypatch.setattr(
        commit_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': '',
                    'priority': 1,
                    'files': ['a.py'],
                }
            },
            [],
        ),
    )
    monkeypatch.setattr(
        commit_cmd,
        'load_claims',
        lambda: {'task-1': {'task_id': 'task-1', 'agent': 'agent-1', 'stale': False}},
    )
    monkeypatch.setattr(commit_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(
        commit_plan,
        'git_status_entries',
        lambda: [{'path': 'a.py', 'untracked': False, 'rename_from': None}],
    )
    monkeypatch.setattr(commit_plan, 'git_diff_numstat', lambda paths: {'a.py': (1, 0)})
    monkeypatch.setattr(commit_plan, 'git_count_file_lines', lambda path: 1)

    class DummyResult:
        def __init__(self, returncode=0, stdout='', stderr=''):
            self.returncode = returncode
            self.stdout = stdout
            self.stderr = stderr

    calls = []

    def fake_git_run(args):
        calls.append(tuple(args))
        if args and args[0] == 'commit':
            return DummyResult(stdout='commit')
        if args[:2] == ['rev-parse', 'HEAD']:
            return DummyResult(stdout='abcd1234\n')
        return DummyResult(stdout='ok')

    monkeypatch.setattr(commit_cmd, 'git_run', fake_git_run)
    monkeypatch.setattr(commit_staging, 'git_run', fake_git_run)

    args = SimpleNamespace(
        agent='agent-1',
        task_id='task-1',
        message='',
        message_template='',
        git_config=None,
        branch_strategy='',
        branch_prefix='',
        push=True,
        remote='',
        dry_run=False,
        plan=False,
        json=False,
        json_lines=False,
        error_only=False,
        json_tag='',
        quiet=True,
        require_enabled=False,
    )
    assert commit_cmd.run_commit(args) == 0
    assert not any(call[:2] == ('push', 'origin') for call in calls)


def test_runtime_autopilot(monkeypatch):
    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    monkeypatch.setattr(runtime_cmd, 'build_state', lambda events: ({'t1': {'id': 't1'}}, []))
    monkeypatch.setattr(runtime_cmd, 'load_events', list)
    monkeypatch.setattr(runtime_cmd, 'load_claims', dict)
    monkeypatch.setattr(runtime_cmd, 'claims_for_agent', lambda agent, claims: [])
    monkeypatch.setattr(runtime_cmd, 'load_score_config', lambda path: {})
    monkeypatch.setattr(runtime_cmd, 'select_candidate', lambda *args, **kwargs: None)
    monkeypatch.setattr(runtime_cmd, '_pulse_agent', lambda *args, **kwargs: 0)
    monkeypatch.setattr(runtime_cmd, 'load_git_config', lambda path: {'enabled': False})
    monkeypatch.setattr(runtime_cmd, 'git_status_entries', list)
    monkeypatch.setattr(runtime_cmd, 'git_is_clean', lambda *args, **kwargs: True)
    monkeypatch.setattr(runtime_cmd, 'run_files', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'run_commit', lambda args: 0)
    monkeypatch.setattr(runtime_cmd, 'analyze_state', lambda tasks, claims: {'warnings': []})
    monkeypatch.setattr(runtime_cmd, 'time', SimpleNamespace(sleep=lambda _v: None))

    args = SimpleNamespace(
        interval=1,
        agent='agent-1',
        max_claims=1,
        quiet=True,
        json_lines=False,
        include_stale=False,
        avoid_overlap=False,
        score_config=None,
        force=False,
        ttl_min=1,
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
