"""Tests for scripts.git.create_task_worktree."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from di_effect_tooling.repo.task_worktree import TaskWorktreeBootstrapResult
from di_effect_tooling.repo.worktree_runtime import PrimaryWorktreeStatus
from di_effect_tooling.repo.worktree_runtime import WorktreeInfo
from scripts.git import create_task_worktree as module

# ============================================================================
# Helpers
# ============================================================================


def _bootstrap_result(
    *,
    primary_root: Path,
    current_root: Path,
    worktree_path: Path,
    created: bool,
    reused_existing: bool,
) -> TaskWorktreeBootstrapResult:
    status = PrimaryWorktreeStatus(
        current_root=current_root,
        expected_branch='dev',
        primary_worktree=WorktreeInfo(
            path=primary_root,
            head='abc123',
            branch='dev',
            is_detached=False,
            is_bare=False,
            is_primary=True,
        ),
        current_worktree=WorktreeInfo(
            path=current_root,
            head='def456',
            branch='dev' if primary_root == current_root else 'task/demo',
            is_detached=False,
            is_bare=False,
            is_primary=(primary_root == current_root),
        ),
        primary_is_current=(primary_root == current_root),
        primary_is_dirty=False,
        primary_matches_expected=True,
    )
    return TaskWorktreeBootstrapResult(
        task_branch='task/demo',
        worktree_path=worktree_path.resolve(),
        created=created,
        reused_existing=reused_existing,
        primary_status=status,
    )


# ============================================================================
# Tests
# ============================================================================


def test_resolve_target_path_returns_none_without_explicit_path() -> None:
    assert module._resolve_target_path(None) is None  # noqa: SLF001


def test_resolve_target_path_resolves_relative_path(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)

    result = module._resolve_target_path('task-root')  # noqa: SLF001

    assert result == (tmp_path / 'task-root').resolve()


def test_run_uses_shared_task_worktree_bootstrap(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    created = tmp_path / 'di-effect-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    calls = []
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: (
            calls.append((args, kwargs))
            or _bootstrap_result(
                primary_root=primary,
                current_root=primary,
                worktree_path=created,
                created=True,
                reused_existing=False,
            )
        ),
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, '_run_post_create_actions', lambda *args, **kwargs: None)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(branch='demo', path=str(created), base_ref='origin/dev'),
        current_root=primary,
    )

    assert code == 0
    assert len(calls) == 1
    args, kwargs = calls[0]
    assert args == (primary,)
    assert kwargs == {
        'branch_name': 'task/demo',
        'target_path': created.resolve(),
        'base_ref': 'origin/dev',
    }


def test_run_reports_reused_worktree(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    linked = tmp_path / 'di-effect-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    messages = []
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap_result(
            primary_root=primary,
            current_root=primary,
            worktree_path=linked,
            created=False,
            reused_existing=True,
        ),
    )
    monkeypatch.setattr(module, 'emit_line', lambda message, **_kwargs: messages.append(message))
    monkeypatch.setattr(module, '_run_post_create_actions', lambda *args, **kwargs: None)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(branch='demo', path=None, base_ref=None),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Reused worktree: {0}'.format(linked.resolve().as_posix())


def test_run_executes_optional_ide_bootstrap_actions(monkeypatch, tmp_path: Path) -> None:
    primary = tmp_path / 'di-effect'
    created = tmp_path / 'di-effect-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    calls = {
        'apply': [],
        'reconcile': [],
        'doctor': [],
        'launcher': [],
        'launch': [],
    }

    def _record_apply(path: Path) -> None:
        calls['apply'].append(path)

    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap_result(
            primary_root=primary,
            current_root=primary,
            worktree_path=created,
            created=True,
            reused_existing=False,
        ),
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, '_apply_ide_template', _record_apply)

    def _record_reconcile(path: Path, *, task_branch: str) -> None:
        calls['reconcile'].append((path, task_branch))

    monkeypatch.setattr(module, '_reconcile_task_execution', _record_reconcile)

    def _record_doctor(path: Path) -> None:
        calls['doctor'].append(path)

    monkeypatch.setattr(module, '_doctor_workspace', _record_doctor)
    monkeypatch.setattr(
        module,
        '_resolve_pycharm_launcher',
        lambda raw_launcher: calls['launcher'].append(raw_launcher) or 'pycharm64.exe',
    )
    monkeypatch.setattr(
        module,
        '_launch_pycharm',
        lambda *, launcher, worktree_root: calls['launch'].append((launcher, worktree_root)),
    )

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            branch='demo',
            path=str(created),
            base_ref=None,
            ide_apply=True,
            open_pycharm=True,
            pycharm_launcher='custom-pycharm',
            execution_reconcile=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert calls['apply'] == [created.resolve()]
    assert calls['reconcile'] == [(created.resolve(), 'task/demo')]
    assert calls['doctor'] == [created.resolve()]
    assert calls['launcher'] == ['custom-pycharm']
    assert calls['launch'] == [('pycharm64.exe', created.resolve())]


def test_run_post_create_actions_can_skip_execution_reconcile(monkeypatch, tmp_path: Path) -> None:
    calls = []

    def _record_reconcile(path: Path, *, task_branch: str) -> None:
        calls.append((path, task_branch))

    monkeypatch.setattr(module, '_reconcile_task_execution', _record_reconcile)

    module._run_post_create_actions(  # noqa: SLF001
        SimpleNamespace(
            ide_apply=False,
            execution_reconcile=False,
            workspace_doctor=False,
            open_pycharm=False,
        ),
        worktree_root=tmp_path,
        task_branch='task/demo',
    )

    assert calls == []


def test_run_post_create_actions_allows_skipping_workspace_doctor(
    monkeypatch, tmp_path: Path
) -> None:
    calls = []

    def _record_doctor(path: Path) -> None:
        calls.append(path)

    monkeypatch.setattr(module, '_doctor_workspace', _record_doctor)

    module._run_post_create_actions(  # noqa: SLF001
        SimpleNamespace(ide_apply=False, workspace_doctor=False, open_pycharm=False),
        worktree_root=tmp_path,
    )

    assert calls == []


def test_resolve_pycharm_launcher_prefers_explicit_option(monkeypatch) -> None:
    monkeypatch.setattr(module, 'find_executable', lambda name: name if name == 'custom' else None)

    assert module._resolve_pycharm_launcher('custom') == 'custom'  # noqa: SLF001


def test_resolve_pycharm_launcher_uses_env_when_option_missing(monkeypatch) -> None:
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)
    monkeypatch.setattr(module, '_iter_windows_launcher_paths', lambda: ())
    monkeypatch.setenv('DI_EFFECT_PYCHARM_LAUNCHER', 'env-launcher')
    monkeypatch.setattr(
        module,
        '_resolve_launcher_token',
        lambda raw: 'resolved-env-launcher' if raw == 'env-launcher' else None,
    )

    assert module._resolve_pycharm_launcher(None) == 'resolved-env-launcher'  # noqa: SLF001


def test_run_returns_error_when_explicit_launcher_cannot_be_resolved(
    monkeypatch,
    tmp_path: Path,
) -> None:
    primary = tmp_path / 'di-effect'
    created = tmp_path / 'di-effect-task-demo'
    primary.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(
        module,
        'ensure_task_worktree',
        lambda *args, **kwargs: _bootstrap_result(
            primary_root=primary,
            current_root=primary,
            worktree_path=created,
            created=True,
            reused_existing=False,
        ),
    )
    monkeypatch.setattr(module, 'emit_line', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, '_reconcile_task_execution', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(module, '_doctor_workspace', lambda _path: None)
    monkeypatch.setattr(
        module,
        '_resolve_pycharm_launcher',
        lambda _raw: (_ for _ in ()).throw(
            RuntimeError('Requested PyCharm launcher was not found')
        ),
    )

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            branch='demo',
            path=str(created),
            base_ref=None,
            ide_apply=False,
            open_pycharm=True,
            pycharm_launcher='missing',
            execution_reconcile=True,
        ),
        current_root=primary,
    )

    assert code == 1
