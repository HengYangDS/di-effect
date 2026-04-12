"""Tests for di_effect_cli.agents.commands.commit.command."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_cli.agents.commands.commit.command as commit_cmd
import di_effect_cli.agents.commands.commit.plan as commit_plan
from tests._json import parse_json_mapping_text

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


def test_commit_command_plan(monkeypatch, tmp_path, capsys):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(commit_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)
    monkeypatch.setattr(commit_cmd, 'git_checkout_branch', lambda branch: True)
    monkeypatch.setattr(commit_plan, 'git_diff_numstat', lambda paths: {'a.py': (1, 0)})
    monkeypatch.setattr(commit_plan, 'git_count_file_lines', lambda path: 1)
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
    payload = parse_json_mapping_text(capsys.readouterr().out)
    assert payload['ok'] is True
    assert payload['plan'] is True
    assert payload.get('skipped') is not True
    assert payload['branch'] == 'task/task-1'


def test_commit_command_plan_human(monkeypatch, tmp_path, capsys):
    paths = _make_paths(tmp_path)
    monkeypatch.setattr(commit_cmd, 'get_paths', lambda: paths)
    monkeypatch.setattr(commit_cmd, 'sync_board', lambda: None)
    monkeypatch.setattr(commit_cmd, 'append_event', lambda event: None)
    monkeypatch.setattr(commit_cmd, 'git_has_staged_changes', lambda: False)
    monkeypatch.setattr(commit_cmd, 'git_checkout_branch', lambda branch: True)
    monkeypatch.setattr(commit_plan, 'git_diff_numstat', lambda paths: {'a.py': (1, 0)})
    monkeypatch.setattr(commit_plan, 'git_count_file_lines', lambda path: 1)
    _patch_commit_worktree(monkeypatch, paths, current_branch='main')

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
