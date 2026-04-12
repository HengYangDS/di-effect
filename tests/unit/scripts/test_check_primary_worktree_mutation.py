"""Tests for scripts.checks.check_primary_worktree_mutation."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.checks import check_primary_worktree_mutation as module

# ============================================================================
# Helpers
# ============================================================================


def _status(
    *,
    primary_root: Path,
    current_root: Path,
    primary_branch: str = 'dev',
    current_branch: str = 'task/demo',
    primary_matches_expected: bool = True,
    primary_is_dirty: bool = False,
) -> PrimaryWorktreeStatus:
    primary_is_current = primary_root == current_root
    return PrimaryWorktreeStatus(
        current_root=current_root,
        expected_branch='dev',
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch=primary_branch,
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=current_root,
            head='def456',
            branch=primary_branch if primary_is_current else current_branch,
            is_detached=False,
            is_bare=False,
            is_primary=primary_is_current,
        ),
        primary_is_current=primary_is_current,
        primary_is_dirty=primary_is_dirty,
        primary_matches_expected=primary_matches_expected,
    )


# ============================================================================
# Tests
# ============================================================================


def test_evaluate_skips_in_hosted_ci(tmp_path: Path) -> None:
    result = module._evaluate(  # noqa: SLF001
        root=tmp_path,
        env={'CI': 'true'},
    )

    assert result.status == 'skip'
    assert 'ephemeral' in result.detail


def test_evaluate_passes_for_linked_worktree(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    linked = tmp_path / 'repo-task-demo'
    status = _status(primary_root=primary, current_root=linked)
    monkeypatch.setattr(module, 'evaluate_primary_worktree_branch', lambda *_a, **_k: status)
    monkeypatch.setattr(module, '_staged_tracked_files', lambda _root: ['packages/demo.py'])

    result = module._evaluate(  # noqa: SLF001
        root=tmp_path,
        env={},
    )

    assert result.status == 'pass'
    assert (
        result.detail == 'validated linked task worktree on task/demo with 1 staged tracked file(s)'
    )


def test_evaluate_passes_for_primary_without_staged_files(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    status = _status(primary_root=primary, current_root=primary, current_branch='dev')
    monkeypatch.setattr(module, 'evaluate_primary_worktree_branch', lambda *_a, **_k: status)
    monkeypatch.setattr(module, '_staged_tracked_files', lambda _root: [])

    result = module._evaluate(  # noqa: SLF001
        root=tmp_path,
        env={},
    )

    assert result.status == 'pass'
    assert result.detail == 'validated primary checkout on dev with no staged tracked changes'


def test_evaluate_fails_when_primary_has_staged_tracked_files(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    status = _status(primary_root=primary, current_root=primary, current_branch='dev')
    monkeypatch.setattr(module, 'evaluate_primary_worktree_branch', lambda *_a, **_k: status)
    monkeypatch.setattr(
        module,
        '_staged_tracked_files',
        lambda _root: ['packages/demo.py', 'docs/guide.md'],
    )

    result = module._evaluate(  # noqa: SLF001
        root=tmp_path,
        env={},
    )

    assert result.status == 'fail'
    assert ('Checkout kind', 'primary') in result.rows
    assert ('Staged tracked files', '2') in result.rows
    assert any(
        'Refusing to commit tracked repo changes from the primary checkout.' in issue
        for issue in result.issues
    )
    assert any('create_task_worktree' in issue for issue in result.issues)
    assert any('integrate_task_branch' in issue for issue in result.issues)


def test_evaluate_fails_closed_when_primary_branch_drifted(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    status = _status(
        primary_root=primary,
        current_root=primary,
        primary_branch='task/bad',
        primary_matches_expected=False,
        primary_is_dirty=True,
    )
    monkeypatch.setattr(module, 'evaluate_primary_worktree_branch', lambda *_a, **_k: status)
    monkeypatch.setattr(module, '_staged_tracked_files', lambda _root: ['packages/demo.py'])

    result = module._evaluate(  # noqa: SLF001
        root=tmp_path,
        env={},
    )

    assert result.status == 'fail'
    assert any('check_primary_worktree_branch --repair' in issue for issue in result.issues)
    assert any('dirty' in issue for issue in result.issues)
    assert any('handoff_primary_worktree' in issue for issue in result.issues)


def test_run_emits_failure_report(monkeypatch, tmp_path: Path) -> None:
    reports = []
    primary = tmp_path / 'repo'
    status = _status(primary_root=primary, current_root=primary, current_branch='dev')
    monkeypatch.setattr(module, 'evaluate_primary_worktree_branch', lambda *_a, **_k: status)
    monkeypatch.setattr(module, '_staged_tracked_files', lambda _root: ['packages/demo.py'])
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    code = module._run(  # noqa: SLF001
        root=tmp_path,
        env={},
    )

    assert code == 1
    assert len(reports) == 1
    rendered, kwargs = reports[0]
    assert 'Primary worktree commit isolation' in rendered
    assert 'linked task worktree' in rendered
    assert 'integrate_task_branch' in rendered
    assert 'handoff_primary_worktree' in rendered
    assert kwargs['level'] == 'error'


def test_run_prepares_cli_args_before_dispatch(monkeypatch, tmp_path: Path) -> None:
    calls = {}

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace()

    def _fake_run(*, root, env):
        calls['run_root'] = root
        calls['run_env'] = env
        return 7

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'os', SimpleNamespace(environ={'CI': 'true'}))

    code = module.run(
        ctx=None,
        config_path='config.toml',
        config_section='tools.checks',
        log_json=True,
    )

    assert code == 7
    assert calls['prepare_kwargs']['config_path'] == 'config.toml'
    assert calls['prepare_kwargs']['config_section'] == 'tools.checks'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    assert calls['run_root'] == tmp_path
    assert calls['run_env'] == {'CI': 'true'}
