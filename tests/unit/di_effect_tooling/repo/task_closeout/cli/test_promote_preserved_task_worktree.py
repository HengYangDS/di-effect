"""Tests for preserved-state promotion CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_closeout.cli.promote_preserved_task_worktree as module
from di_effect_tooling.repo.task_worktree.handoff.scope import DirtyWorktreeScope
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _result(primary_root: Path, source_root: Path, target_root: Path) -> object:
    return TestNamespace(
        source_branch='task/demo-handoff-20260401-140000',
        source_worktree_path=source_root.resolve(),
        task_branch='task/demo',
        worktree_path=target_root.resolve(),
        scope=DirtyWorktreeScope(
            staged_patch='stage',
            unstaged_patch='work',
            tracked_paths=('packages/demo.py',),
            untracked_paths=('notes.txt',),
        ),
        retirement_result=TestNamespace(
            archive_result=TestNamespace(archive_root=(primary_root / 'archive').resolve())
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_promotion_summary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-demo-handoff'
    target = tmp_path / 'repo-task-demo'
    monkeypatch.setattr(
        module,
        'promote_preserved_task_worktree',
        lambda *args, **kwargs: _result(primary, source, target),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo-handoff-20260401-140000',
            branch=None,
            path=None,
            base_ref=None,
            expected_primary_branch=None,
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Preserved source branch: task/demo-handoff-20260401-140000'
    assert any('Promoted task branch: task/demo' in message for message in messages)
    assert any(
        'Transferred scope: 1 tracked path(s), 1 untracked path(s).' in message
        for message in messages
    )
    assert any(
        'Retired preserved source worktree after promotion.' in message for message in messages
    )
    assert any('Retirement archive root:' in message for message in messages)


def test_run_reports_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    monkeypatch.setattr(
        module,
        'promote_preserved_task_worktree',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('promotion failed')),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo-handoff-20260401-140000',
            branch=None,
            path=None,
            base_ref=None,
            expected_primary_branch=None,
            delete=False,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['promotion failed']


def test_run_resolves_relative_path_and_options(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    source = tmp_path / 'repo-task-demo-handoff'
    target = tmp_path / 'repo-task-demo'
    calls = {}

    def _fake_promote_preserved_task_worktree(*args: object, **kwargs: object) -> object:
        calls['args'] = args
        calls['kwargs'] = kwargs
        return _result(primary, source, target)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        module, 'promote_preserved_task_worktree', _fake_promote_preserved_task_worktree
    )
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo-handoff-20260401-140000',
            branch='demo',
            path='repo-task-demo',
            base_ref='task/demo-handoff-20260401-140000',
            expected_primary_branch=' dev ',
            delete=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert calls['args'] == (primary,)
    assert calls['kwargs']['branch_name'] == 'demo'
    assert calls['kwargs']['target_path'] == (tmp_path / 'repo-task-demo').resolve()
    assert calls['kwargs']['base_ref'] == 'task/demo-handoff-20260401-140000'
    assert calls['kwargs']['expected_primary_branch'] == 'dev'
    assert calls['kwargs']['delete'] is True


def test_run_prepares_cli_args_before_dispatch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = {}
    ctx = object()

    def _fake_prepare_cli_args(ctx_value: object, **kwargs: object) -> object:
        calls['ctx'] = ctx_value
        calls['cli_kwargs'] = kwargs
        return TestNamespace(
            source_branch=kwargs['source_branch'],
            branch=kwargs['branch'],
            path=kwargs['path'],
            base_ref=kwargs['base_ref'],
            expected_primary_branch=kwargs['expected_primary_branch'],
            delete=kwargs['delete'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args: object, *, current_root: object) -> int:
        calls['run'] = (args, current_root)
        return 17

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        source_branch='task/preserved-demo',
        branch='task/demo',
        path='target',
        base_ref='origin/dev',
        expected_primary_branch='dev',
        delete=True,
        config_path='config.toml',
        config_section='tools.promote_preserved',
        log_json=True,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['run'][0].source_branch == 'task/preserved-demo'
    assert calls['run'][0].branch == 'task/demo'
    assert calls['run'][0].path == 'target'
    assert calls['run'][0].base_ref == 'origin/dev'
    assert calls['run'][0].expected_primary_branch == 'dev'
    assert calls['run'][0].delete is True
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.promote_preserved'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__).resolve()
    assert calls['run'][1] == tmp_path
