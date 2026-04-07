"""Tests for .githooks/prepare-commit-msg."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path


# ============================================================================
# Helpers
# ============================================================================


def _load_prepare_commit_msg_module():
    root = Path(__file__).resolve().parents[3]
    hooks_dir = root / '.githooks'
    script_path = hooks_dir / 'prepare-commit-msg'
    sys.path.insert(0, str(hooks_dir))
    try:
        loader = SourceFileLoader('prepare_commit_msg_hook', str(script_path))
        spec = importlib.util.spec_from_loader('prepare_commit_msg_hook', loader)
        if spec is None or spec.loader is None:
            raise RuntimeError(f'Unable to load prepare-commit-msg hook at {script_path}')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


prepare_commit_msg_hook = _load_prepare_commit_msg_module()


# ============================================================================
# Tests
# ============================================================================


def test_main_runs_branch_guard_before_mutation_guard(monkeypatch):
    calls = []
    monkeypatch.setattr(
        prepare_commit_msg_hook,
        '_shared_run_primary_worktree_branch_guard',
        lambda **_kwargs: calls.append('branch') or 0,
    )
    monkeypatch.setattr(
        prepare_commit_msg_hook,
        '_shared_run_primary_worktr*kee_mutation_guard',
        lambda **_kwargs: calls.append('mutation') or 0,
    )

    code = prepare_commit_msg_hook.main()

    assert code == 0
    assert calls == ['branch', 'mutation']


def test_main_returns_branch_guard_failure_without_running_mutation_guard(monkeypatch):
    calls = []
    monkeypatch.setattr(
        prepare_commit_msg_hook,
        '_shared_run_primary_worktree_branch_guard',
        lambda **_kwargs: calls.append('branch') or 7,
    )
    monkeypatch.setattr(
        prepare_commit_msg_hook,
        '_shared_run_primary_worktree_mutation_guard',
        lambda **_kwargs: calls.append('mutation') or 0,
    )

    code = prepare_commit_msg_hook.main()

    assert code == 7
    assert calls == ['branch']


def test_main_returns_mutation_guard_failure(monkeypatch):
    calls = []
    monkeypatch.setattr(
        prepare_commit_msg_hook,
        '_shared_run_primary_worktree_branch_guard',
        lambda **_kwargs: calls.append('branch') or 0,
    )
    monkeypatch.setattr(
        prepare_commit_msg_hook,
        '_shared_run_primary_worktree_mutation_guard',
        lambda **_kwargs: calls.append('mutation') or 9,
    )

    code = prepare_commit_msg_hook.main()

    assert code == 9
    assert calls == ['branch', 'mutation']
