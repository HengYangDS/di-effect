"""Tests for .githooks/_cleanup_branches.py helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
from pathlib import Path
from types import SimpleNamespace

# ============================================================================
# Helpers
# ============================================================================


def _load_cleanup_module():
    root = Path(__file__).resolve().parents[3]
    script_path = root / '.githooks' / '_cleanup_branches.py'
    spec = importlib.util.spec_from_file_location('cleanup_branches_hook', script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f'Unable to load cleanup hook at {script_path}')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cleanup = _load_cleanup_module()

# ============================================================================
# Tests
# ============================================================================


def test_parse_branch_lines_removes_current_marker():
    parsed = cleanup._parse_branch_lines('  main\n* feature/a\n\n  dev\n')  # noqa: SLF001
    assert parsed == ['main', 'feature/a', 'dev']


def test_env_flag_parses_boolean_values(monkeypatch):
    monkeypatch.setenv('HOOK_FLAG', 'yes')
    assert cleanup._env_flag('HOOK_FLAG', default=False) is True  # noqa: SLF001
    monkeypatch.setenv('HOOK_FLAG', 'off')
    assert cleanup._env_flag('HOOK_FLAG', default=True) is False  # noqa: SLF001
    monkeypatch.delenv('HOOK_FLAG', raising=False)
    assert cleanup._env_flag('HOOK_FLAG', default=True) is True  # noqa: SLF001


def test_delete_remote_agents_normalizes_origin_prefix(monkeypatch):
    commands = []

    def _fake_run_git(args, *, check, capture=True):
        commands.append(list(args))
        return SimpleNamespace(stdout='')

    monkeypatch.setattr(cleanup, '_run_git', _fake_run_git)
    monkeypatch.setattr(cleanup, '_emit', lambda *_a, **_k: None)

    cleanup._delete_remote_agents(  # noqa: SLF001
        ['origin/agents/cleanup-task', 'agents/manual-task'],
        dry_run=False,
        quiet=True,
    )

    assert ['push', 'origin', '--delete', 'agents/cleanup-task'] in commands
    assert ['push', 'origin', '--delete', 'agents/manual-task'] in commands


def test_main_filters_local_and_remote_merged_branches(monkeypatch):
    calls = []
    local_deleted = []
    remote_deleted = []

    def _fake_run_git(args, *, check, capture=True):
        calls.append(list(args))
        if list(args) == ['branch', '--merged']:
            return SimpleNamespace(
                stdout='* main\n  dev\n  agents/cleanup-me\n  task/keep-me\n  feature/keep\n'
            )
        if list(args) == ['branch', '-r', '--merged']:
            return SimpleNamespace(stdout='  origin/agents/pr-123\n  origin/feature/skip\n')
        return SimpleNamespace(stdout='')

    monkeypatch.setattr(cleanup, '_current_branch', lambda: 'main')
    monkeypatch.setattr(cleanup, '_run_git', _fake_run_git)
    monkeypatch.setattr(cleanup, '_active_worktree_branches', lambda: ['task/keep-me'])

    def _capture_local(branches, *, dry_run, quiet):
        del dry_run, quiet
        local_deleted.extend(branches)

    def _capture_remote(branches, *, dry_run, quiet):
        del dry_run, quiet
        remote_deleted.extend(branches)

    monkeypatch.setattr(
        cleanup,
        '_delete_local',
        _capture_local,
    )
    monkeypatch.setattr(
        cleanup,
        '_delete_remote_agents',
        _capture_remote,
    )

    def _noop_maintenance():
        return None

    monkeypatch.setattr(cleanup, '_run_maintenance', _noop_maintenance)
    monkeypatch.delenv('DRY_RUN', raising=False)
    monkeypatch.delenv('QUIET', raising=False)

    assert cleanup.main() == 0
    assert ['fetch', '--prune', '--prune-tags', '--quiet'] in calls
    assert local_deleted == ['agents/cleanup-me']
    assert remote_deleted == ['origin/agents/pr-123']
