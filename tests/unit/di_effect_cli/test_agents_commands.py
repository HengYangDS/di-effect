"""Tests for di_effect_cli.agents command helpers."""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.claims as claims_cmd
import di_effect_cli.agents.commands.handoffs as handoffs_cmd
import di_effect_cli.agents.commands.runtime as runtime_cmd
import di_effect_cli.agents.commands.tasks as tasks_cmd
import di_effect_cli.agents.commands.validators as validators
import di_effect_cli.agents.core.constants as constants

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
        events_file=base_dir / 'events.log',
        board_file=base_dir / 'board.md',
        claims_dir=base_dir / 'claims',
        handoffs_dir=base_dir / 'handoffs',
        lock_file=base_dir / '.lock',
        git_lock_file=base_dir / 'git.lock',
    )


def _patch_claim_binding(
    monkeypatch,
    paths: SimpleNamespace,
    *,
    task_branch: str = 'task/task-1',
    current_branch: str = 'task/task-1',
    current_checkout_kind: str = 'linked',
    primary_matches_expected: bool = True,
) -> None:
    primary_root = paths.root.parent / 'primary'
    expected_checkout_root = paths.root.parent / task_branch.replace('/', '-')
    monkeypatch.setattr(
        claims_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            task_branch=task_branch,
            current_root=paths.root,
            current_branch=current_branch,
            current_checkout_kind=current_checkout_kind,
            primary_root=primary_root,
            primary_expected_branch='dev',
            primary_matches_expected=primary_matches_expected,
            expected_task_worktree_path=expected_checkout_root,
        ),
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
    assert validators.branch_strategy_option('task') == 'task'
    assert validators.branch_strategy_option('none') == 'none'
    assert validators.branch_strategy_option('') == ''

    try:
        validators.branch_strategy_option('agent')
        assert False, 'Expected BadParameter'
    except Exception as exc:
        assert exc.__class__.__name__ == 'BadParameter'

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


def test_task_add_blocked_requires_reason(monkeypatch):
    monkeypatch.setattr(tasks_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(tasks_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(tasks_cmd, 'build_state', lambda events: ({}, []))
    monkeypatch.setattr(tasks_cmd, 'load_events', list)
    monkeypatch.setattr(tasks_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        title='Title',
        status='blocked',
        scope='scope',
        priority=1,
        files='a.py',
        files_from_git=False,
        goal='Wait for dependency',
        reason='',
        acceptance=['dependency resolved'],
        risk_budget='low',
        responsible_agent_id='agent-1',
        task_branch='task/task-1',
        commit_type='chore',
        depends_on=None,
        context_ref=None,
        shared_files='',
        shared_file_owner_task_id='',
        commit_cadence_minutes=None,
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
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(claims_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: ({'task-1': {'task_branch': 'task/task-1', 'depends_on_task_ids': []}}, []),
    )
    monkeypatch.setattr(
        claims_cmd,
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
        task_id='task-1', ttl_minutes=5, force=False, agent='agent-1', sync_files=True
    )
    assert claims_cmd.run_claim(args) == 0

    args = SimpleNamespace(task_id='task-1', status='next', agent='agent-1')
    assert claims_cmd.run_release(args) == 0

    args = SimpleNamespace(
        task_id=None,
        message='note',
        agent='agent-1',
        kind='context',
        related_task=['task-2'],
        ref=['docs/spec.md'],
    )
    assert claims_cmd.run_note(args) == 0


def test_task_handoff_command(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.handoffs_dir.mkdir(parents=True, exist_ok=True)
    recorded = []
    monkeypatch.setattr(handoffs_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(handoffs_cmd, 'ensure_layout', lambda: None)
    monkeypatch.setattr(handoffs_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(handoffs_cmd, 'append_event', recorded.append)
    monkeypatch.setattr(handoffs_cmd, 'load_events', list)
    monkeypatch.setattr(
        handoffs_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'id': 'task-1',
                    'title': 'Task 1',
                    'status': 'now',
                    'scope': 'core',
                    'task_branch': 'task/task-1',
                }
            },
            [],
        ),
    )
    monkeypatch.setattr(
        handoffs_cmd,
        'load_claims',
        lambda: {
            'task-1': {
                'task_id': 'task-1',
                'agent': 'agent-1',
                'task_branch': 'task/task-1',
                'checkout_root': paths.root.as_posix(),
                'checkout_branch': 'task/task-1',
                'checkout_kind': 'linked',
                'expected_checkout_root': (paths.root.parent / 'task-task-1').as_posix(),
            }
        },
    )
    monkeypatch.setattr(handoffs_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        last_step='Implemented branch binding.',
        next_action='Run targeted gates.',
        blocker=['None'],
        evidence_ref=['var/evidence/demo/report.txt'],
        spec_ref=['openspec/changes/enforce-primary-worktree-dev/proposal.md'],
        rollback_hint='Re-claim the task before resuming.',
        force=False,
        quiet=True,
        agent='agent-1',
    )
    assert handoffs_cmd.run_task_handoff(args) == 0
    assert (paths.handoffs_dir / 'task-1.md').is_file()
    assert (paths.handoffs_dir / 'task-1.json').is_file()
    assert recorded
    assert recorded[0]['type'] == 'task.handoff'


def test_claim_sync_no_git_status_files_human(monkeypatch, capsys):
    monkeypatch.setattr(claims_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(claims_cmd, 'task_exists', lambda _task: True)
    monkeypatch.setattr(claims_cmd, 'claim_task', lambda *args, **kwargs: 0)
    monkeypatch.setattr(claims_cmd, 'git_status_files', list)

    args = SimpleNamespace(
        task_id='task-1',
        ttl_minutes=5,
        force=False,
        agent='agent-1',
        sync_files=True,
        bootstrap_worktree=False,
    )
    assert claims_cmd.run_claim(args) == 0
    out = capsys.readouterr().out
    assert 'Claim Sync' in out
    assert 'task-1' in out
    assert 'No git status files found for sync.' in out


def test_run_claim_bootstraps_primary_checkout(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    linked = tmp_path / 'di-effect-task-task-1'
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: ({'task-1': {'task_branch': 'task/task-1', 'depends_on_task_ids': []}}, []),
    )
    monkeypatch.setattr(
        claims_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='dev',
            current_checkout_kind='primary',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=linked,
        ),
    )
    monkeypatch.setattr(
        claims_cmd,
        'ensure_task_worktree',
        lambda *args, **kwargs: SimpleNamespace(worktree_path=linked, task_branch='task/task-1'),
    )
    commands = []

    def _fake_run_command(command, **kwargs):  # noqa: ANN001
        commands.append((list(command), kwargs))
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(claims_cmd, 'run_command', _fake_run_command)

    args = SimpleNamespace(
        task_id='task-1',
        ttl_minutes=5,
        force=False,
        agent='agent-1',
        sync_files=False,
        bootstrap_worktree=True,
    )

    assert claims_cmd.run_claim(args) == 0
    assert commands[0][0][:4] == [
        claims_cmd.sys.executable,
        '-m',
        'di_effect_cli.agents.cli',
        'claim',
    ]
    assert commands[0][0][4:] == ['task-1', '--ttl-min', '5']
    assert commands[0][1]['cwd'] == linked


def test_claim_task_rejects_primary_checkout(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: None)
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(claims_cmd, 'load_claims', dict)
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: ({'task-1': {'task_branch': 'task/task-1', 'depends_on_task_ids': []}}, []),
    )
    monkeypatch.setattr(
        claims_cmd,
        'describe_task_worktree_binding',
        lambda *args, **kwargs: SimpleNamespace(
            current_root=paths.root,
            current_branch='dev',
            current_checkout_kind='primary',
            primary_root=paths.root,
            primary_expected_branch='dev',
            primary_matches_expected=True,
            task_branch='task/task-1',
            expected_task_worktree_path=paths.root / 'linked-task-1',
        ),
    )

    assert claims_cmd.claim_task('task-1', 'agent-1', 5, False) != 0


def test_claim_task_rejects_active_unshared_overlap(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    foreign_root = tmp_path / 'foreign'
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: None)
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(
        claims_cmd,
        'load_claims',
        lambda: {
            'task-2': {
                'task_id': 'task-2',
                'agent': 'agent-2',
                'stale': False,
                'checkout_root': foreign_root.as_posix(),
            }
        },
    )
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'task_branch': 'task/task-1',
                    'depends_on_task_ids': [],
                    'status': 'next',
                    'files': ['conflict.py'],
                    'shared_files': [],
                    'shared_file_owner_task_id': '',
                },
                'task-2': {
                    'task_branch': 'task/task-2',
                    'depends_on_task_ids': [],
                    'status': 'now',
                    'files': ['conflict.py'],
                    'shared_files': [],
                    'shared_file_owner_task_id': '',
                },
            },
            [],
        ),
    )
    monkeypatch.setattr(
        claims_cmd,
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

    assert claims_cmd.claim_task('task-1', 'agent-1', 5, False) != 0


def test_claim_task_rejects_active_checkout_reuse(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: None)
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(
        claims_cmd,
        'load_claims',
        lambda: {
            'task-2': {
                'task_id': 'task-2',
                'agent': 'agent-2',
                'stale': False,
                'checkout_root': paths.root.as_posix(),
            }
        },
    )
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: ({'task-1': {'task_branch': 'task/task-1', 'depends_on_task_ids': []}}, []),
    )
    monkeypatch.setattr(
        claims_cmd,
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

    assert claims_cmd.claim_task('task-1', 'agent-1', 5, False) != 0


def test_claim_task_allows_active_shared_owned_overlap(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    paths.claims_dir.mkdir(parents=True, exist_ok=True)
    foreign_root = tmp_path / 'foreign'
    monkeypatch.setattr(claims_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(claims_cmd, 'ensure_layout', lambda: None)
    monkeypatch.setattr(claims_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(claims_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(claims_cmd, 'load_events', list)
    monkeypatch.setattr(
        claims_cmd,
        'load_claims',
        lambda: {
            'task-2': {
                'task_id': 'task-2',
                'agent': 'agent-2',
                'stale': False,
                'checkout_root': foreign_root.as_posix(),
            }
        },
    )
    monkeypatch.setattr(
        claims_cmd,
        'build_state',
        lambda events: (
            {
                'task-1': {
                    'task_branch': 'task/task-1',
                    'depends_on_task_ids': [],
                    'status': 'next',
                    'files': ['shared.py'],
                    'shared_files': ['shared.py'],
                    'shared_file_owner_task_id': 'task-1',
                },
                'task-2': {
                    'task_branch': 'task/task-2',
                    'depends_on_task_ids': [],
                    'status': 'now',
                    'files': ['shared.py'],
                    'shared_files': ['shared.py'],
                    'shared_file_owner_task_id': 'task-1',
                },
            },
            [],
        ),
    )
    monkeypatch.setattr(
        claims_cmd,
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

    assert claims_cmd.claim_task('task-1', 'agent-1', 5, False) == 0


def test_move_blocked_requires_reason(monkeypatch):
    monkeypatch.setattr(tasks_cmd, 'get_agent_id', lambda args: args.agent)
    monkeypatch.setattr(tasks_cmd, 'task_exists', lambda _task: True)

    args = SimpleNamespace(task_id='task-1', status='blocked', reason='', agent='agent-1')
    assert tasks_cmd.run_move(args) != 0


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
        ttl_minutes=1,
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
        ttl_minutes=1,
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


def test_runtime_autopilot(monkeypatch):
    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    monkeypatch.setattr(runtime_cmd, '_autopilot_checkout_error', lambda: '')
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


def test_runtime_autopilot_rejects_primary_checkout(monkeypatch):
    monkeypatch.setattr(runtime_cmd, 'get_agent_id', lambda args: 'agent-1')
    monkeypatch.setattr(
        runtime_cmd,
        '_autopilot_checkout_error',
        lambda: 'Refusing to run autopilot from the primary checkout /repo.',
    )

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
