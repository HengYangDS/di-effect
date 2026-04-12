"""Tests for scripts.checks.check_primary_worktree_branch."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.checks import check_primary_worktree_branch as module

# ============================================================================
# Helpers
# ============================================================================


def _status(*, primary_root: Path, current_root: Path, matches: bool) -> PrimaryWorktreeStatus:
    return PrimaryWorktreeStatus(
        current_root=current_root,
        expected_branch='dev',
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev' if matches else 'task/bad',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=current_root,
            head='def456',
            branch='dev' if current_root == primary_root and matches else 'task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=(primary_root == current_root),
        ),
        primary_is_current=(primary_root == current_root),
        primary_is_dirty=False,
        primary_matches_expected=matches,
    )


# ============================================================================
# Tests
# ============================================================================


def test_evaluate_or_repair_skips_in_hosted_ci(tmp_path: Path) -> None:
    result = module._evaluate_or_repair(  # noqa: SLF001
        root=tmp_path,
        env={'CI': 'true'},
        repair=False,
        expected_branch=None,
    )

    assert result.status == 'skip'
    assert 'ephemeral' in result.detail


def test_evaluate_or_repair_passes_when_primary_matches_expected(
    monkeypatch,
    tmp_path: Path,
) -> None:
    status = _status(primary_root=tmp_path / 'repo', current_root=tmp_path / 'repo', matches=True)
    monkeypatch.setattr(
        module, 'evaluate_primary_worktree_branch', lambda *_args, **_kwargs: status
    )

    result = module._evaluate_or_repair(  # noqa: SLF001
        root=tmp_path,
        env={},
        repair=False,
        expected_branch=None,
    )

    assert result.status == 'pass'
    assert result.detail == 'validated primary checkout on dev'


def test_evaluate_or_repair_repairs_when_requested(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    linked = tmp_path / 'repo-task-demo'
    drifting = _status(primary_root=primary, current_root=linked, matches=False)
    repaired = _status(primary_root=primary, current_root=linked, matches=True)
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: drifting,
    )
    monkeypatch.setattr(
        module, 'repair_primary_worktree_branch', lambda *_args, **_kwargs: repaired
    )

    result = module._evaluate_or_repair(  # noqa: SLF001
        root=tmp_path,
        env={},
        repair=True,
        expected_branch=None,
    )

    assert result.status == 'pass'
    assert (
        result.detail
        == 'repaired primary checkout on dev while current worktree stays on task/demo'
    )


def test_evaluate_or_repair_reports_drift_rows(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    linked = tmp_path / 'repo-task-demo'
    drifting = _status(primary_root=primary, current_root=linked, matches=False)
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: drifting,
    )

    result = module._evaluate_or_repair(  # noqa: SLF001
        root=tmp_path,
        env={},
        repair=False,
        expected_branch=None,
    )

    assert result.status == 'fail'
    assert ('Primary branch', 'task/bad') in result.rows
    assert any('Primary worktree drifted from dev to task/bad.' in issue for issue in result.issues)


def test_run_emits_failure_report(monkeypatch, tmp_path: Path) -> None:
    reports = []
    primary = tmp_path / 'repo'
    linked = tmp_path / 'repo-task-demo'
    drifting = _status(primary_root=primary, current_root=linked, matches=False)
    monkeypatch.setattr(
        module,
        'evaluate_primary_worktree_branch',
        lambda *_args, **_kwargs: drifting,
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    code = module._run(  # noqa: SLF001
        SimpleNamespace(repair=False, expected_branch=None),
        root=tmp_path,
        env={},
    )

    assert code == 1
    assert len(reports) == 1
    rendered, kwargs = reports[0]
    assert 'Primary worktree branch' in rendered
    assert 'Keep the primary checkout on dev' in rendered
    assert 'handoff_primary_worktree' in rendered
    assert kwargs['level'] == 'error'


def test_run_prepares_cli_args_before_dispatch(monkeypatch, tmp_path: Path) -> None:
    calls = {}

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(repair=kwargs['repair'], expected_branch=kwargs['expected_branch'])

    def _fake_run(args, *, root, env):
        calls['run_args'] = args
        calls['run_root'] = root
        calls['run_env'] = env
        return 7

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(module, '_run', _fake_run)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'os', SimpleNamespace(environ={'CI': 'true'}))

    code = module.run(
        ctx=None,
        repair=True,
        expected_branch='dev',
        config_path='config.toml',
        config_section='tools.checks',
        log_json=True,
    )

    assert code == 7
    assert calls['prepare_kwargs']['config_path'] == 'config.toml'
    assert calls['prepare_kwargs']['config_section'] == 'tools.checks'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == Path(module.__file__)
    assert calls['run_args'].repair is True
    assert calls['run_args'].expected_branch == 'dev'
    assert calls['run_root'] == tmp_path
    assert calls['run_env'] == {'CI': 'true'}
