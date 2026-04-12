"""Tests for di_effect_cli.agents command helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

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


def test_task_update_persists_kernel_compaction_metadata(monkeypatch):
    recorded = {}

    def record_event(event):
        recorded.setdefault('events', []).append(event)

    monkeypatch.setattr(tasks_cmd, 'append_event', record_event)
    monkeypatch.setattr(tasks_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(
        tasks_cmd,
        'build_state',
        lambda _events: (
            {
                'task-1': {
                    'title': 'Title',
                    'scope': 'scope',
                    'goal': 'Deliver a safe change',
                    'acceptance': ['Tests pass'],
                    'risk_budget': 'medium',
                    'responsible_agent_id': 'agent-1',
                    'files': ['a.py'],
                }
            },
            [],
        ),
    )
    monkeypatch.setattr(tasks_cmd, 'load_events', list)
    monkeypatch.setattr(tasks_cmd, 'get_agent_id', lambda args: args.agent)

    args = SimpleNamespace(
        task_id='task-1',
        title='Title',
        scope='scope',
        goal='Deliver a safe change',
        acceptance=['Tests pass'],
        risk_budget='medium',
        responsible_agent_id='agent-1',
        priority=1,
        files='a.py',
        files_from_git=False,
        agent='agent-1',
        recommended_lane='kernel',
        kernel_compaction_frontload=True,
        compaction_required=True,
        transition_reuse_decisions=['extract'],
        subject_ids=['repo.kernel'],
        transition_ids=['transition.commit.repo.kernel'],
    )

    assert tasks_cmd.run_task_update(args) == 0
    assert recorded['events'][0]['recommended_lane'] == 'kernel'
    assert recorded['events'][0]['kernel_compaction_frontload'] is True
    assert recorded['events'][0]['compaction_required'] is True
    assert recorded['events'][0]['transition_reuse_decisions'] == ['extract']
    assert recorded['events'][0]['subject_ids'] == ['repo.kernel']
    assert recorded['events'][0]['transition_ids'] == ['transition.commit.repo.kernel']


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
