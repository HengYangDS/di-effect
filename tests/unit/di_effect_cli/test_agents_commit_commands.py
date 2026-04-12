"""Tests for di_effect_cli.agents.commands.commit.command."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.commit.command as commit_cmd
import di_effect_cli.agents.commands.commit.coordination as commit_coordination
import di_effect_cli.agents.commands.commit.plan as commit_plan
import di_effect_cli.agents.commands.commit.staging as commit_staging
import di_effect_cli.agents.core.time as time_mod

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


def _patch_commit_worktree(
    monkeypatch,
    paths: SimpleNamespace,
    *,
    current_branch: str = 'task/task-1',
    primary_branch: str = 'dev',
    primary_is_current: bool = False,
    primary_matches_expected: bool = True,
    primary_is_dirty: bool = False,
) -> None:
    del primary_branch, primary_is_current, primary_matches_expected, primary_is_dirty
    monkeypatch.setattr(commit_cmd, 'git_current_branch', lambda: current_branch)
    monkeypatch.setattr(
        commit_cmd,
        'task_worktree_coordination_error',
        lambda **kwargs: '',
    )


# ============================================================================
# Tests
# ============================================================================


def test_commit_command_execute(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    _patch_commit_worktree(monkeypatch, paths)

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
        lambda: {
            'task-1': {
                'task_id': 'task-1',
                'agent': 'agent-1',
                'stale': False,
                'task_branch': 'task/task-1',
                'checkout_root': paths.root.as_posix(),
                'checkout_branch': 'task/task-1',
                'checkout_kind': 'linked',
            }
        },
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
    _patch_commit_worktree(monkeypatch, paths)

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
        lambda: {
            'task-1': {
                'task_id': 'task-1',
                'agent': 'agent-1',
                'stale': False,
                'task_branch': 'task/task-1',
                'checkout_root': paths.root.as_posix(),
                'checkout_branch': 'task/task-1',
                'checkout_kind': 'linked',
            }
        },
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
    _patch_commit_worktree(monkeypatch, paths)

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
            'task-1': {
                'task_id': 'task-1',
                'agent': 'agent-1',
                'stale': False,
                'task_branch': 'task/task-1',
                'checkout_root': paths.root.as_posix(),
                'checkout_branch': 'task/task-1',
                'checkout_kind': 'linked',
            },
            'task-2': {
                'task_id': 'task-2',
                'agent': 'agent-2',
                'stale': False,
                'task_branch': 'task/task-2',
                'checkout_root': (paths.root.parent / 'task-task-2').as_posix(),
                'checkout_branch': 'task/task-2',
                'checkout_kind': 'linked',
            },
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
    monkeypatch.setattr(commit_coordination, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(commit_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)
    _patch_commit_worktree(monkeypatch, paths, current_branch='main')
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
                    'task_branch': 'task/task-1',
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
            'task-1': {
                'task_id': 'task-1',
                'agent': 'agent-1',
                'stale': False,
                'task_branch': 'task/task-1',
                'checkout_root': paths.root.as_posix(),
            },
            'task-2': {
                'task_id': 'task-2',
                'agent': 'agent-2',
                'stale': False,
                'task_branch': 'task/task-2',
                'checkout_root': paths.root.as_posix(),
            },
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


def test_commit_command_allows_plan_when_foreign_claim_is_other_worktree(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(commit_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)
    _patch_commit_worktree(monkeypatch, paths)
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
                    'task_branch': 'task/task-1',
                    'scope': '',
                    'priority': 1,
                    'files': ['a.py'],
                },
                'task-2': {
                    'id': 'task-2',
                    'title': 'Task 2',
                    'status': 'now',
                    'task_branch': 'task/task-2',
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
            'task-1': {
                'task_id': 'task-1',
                'agent': 'agent-1',
                'stale': False,
                'task_branch': 'task/task-1',
                'checkout_root': paths.root.as_posix(),
            },
            'task-2': {
                'task_id': 'task-2',
                'agent': 'agent-2',
                'stale': False,
                'task_branch': 'task/task-2',
                'checkout_root': (paths.root.parent / 'other-worktree').as_posix(),
            },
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

    assert commit_cmd.run_commit(args) == 0
    assert called['checkout'] is False


def test_commit_command_defers_push_on_recent_foreign_push(monkeypatch, tmp_path):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    _patch_commit_worktree(monkeypatch, paths)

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
        lambda: {
            'task-1': {
                'task_id': 'task-1',
                'agent': 'agent-1',
                'stale': False,
                'task_branch': 'task/task-1',
                'checkout_root': paths.root.as_posix(),
                'checkout_branch': 'task/task-1',
                'checkout_kind': 'linked',
            }
        },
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
