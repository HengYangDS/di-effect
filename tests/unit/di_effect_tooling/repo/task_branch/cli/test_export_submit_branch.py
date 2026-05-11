"""Tests for task-branch submit-export CLI wiring."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.task_branch.cli.export_submit_branch as module
from di_effect_tooling.repo.task_branch.integration.workflow import TaskBranchSubmitResult
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.task_worktree._support import primary_status
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines
from tests.unit.di_effect_tooling.support.reporting import silence_emit_lines

# ============================================================================
# Private Helpers
# ============================================================================


def _result(
    primary_root: Path,
    integration_root: Path,
    *,
    remote_submit_branch: object = 'submit/demo',
    pushed_refs: object = ('submit/demo',),
) -> TaskBranchSubmitResult:
    return TaskBranchSubmitResult(
        source_branch='task/demo',
        submit_branch='submit/demo',
        remote_submit_branch=remote_submit_branch,
        integration_branch='dev',
        integration_worktree_branch='integration/dev',
        integration_worktree_path=integration_root.resolve(),
        replayed_commits=('c1', 'c2'),
        exported_commit='submitsha',
        pushed_refs=pushed_refs,
        primary_status=primary_status(primary_root, primary_root),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_emits_submit_summary(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    integration_root = tmp_path / 'repo-integration-dev'
    monkeypatch.setattr(
        module,
        'export_submit_branch',
        lambda *args, **kwargs: _result(primary, integration_root),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo',
            path=None,
            expected_primary_branch=None,
            submit_branch=None,
            remote_branch=None,
            push=True,
        ),
        current_root=primary,
    )

    assert code == 0
    assert messages[0] == 'Source task branch: task/demo'
    assert any('Exported submit branch: submit/demo' in message for message in messages)
    assert any('Integration worktree:' in message for message in messages)
    assert any('Replay commits: 2' in message for message in messages)
    assert any('Exported commit: submitsha' in message for message in messages)
    assert any('Pushed refs: submit/demo' in message for message in messages)
    assert any('Primary checkout remains on dev' in message for message in messages)


def test_run_emits_remote_submit_branch_when_distinct(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    integration_root = tmp_path / 'repo-integration-dev'
    monkeypatch.setattr(
        module,
        'export_submit_branch',
        lambda *args, **kwargs: _result(
            primary,
            integration_root,
            remote_submit_branch='submit/demo-review',
            pushed_refs=(),
        ),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo',
            path=None,
            expected_primary_branch='dev',
            submit_branch='submit/demo',
            remote_branch='submit/demo-review',
            push=False,
        ),
        current_root=primary,
    )

    assert code == 0
    assert any('Remote submit branch: submit/demo-review' in message for message in messages)
    assert not any('Pushed refs:' in message for message in messages)


def test_run_reports_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    primary = tmp_path / 'repo'
    monkeypatch.setattr(
        module,
        'export_submit_branch',
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError('submit export failed')),
    )
    messages = capture_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo',
            path=None,
            expected_primary_branch=None,
            submit_branch=None,
            remote_branch=None,
            push=False,
        ),
        current_root=primary,
    )

    assert code == 2
    assert messages == ['submit export failed']


def test_run_resolves_relative_path_and_trims_branch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    primary = tmp_path / 'repo'
    calls = {}

    def _fake_export_submit_branch(*args: object, **kwargs: object) -> object:
        calls['args'] = args
        calls['kwargs'] = kwargs
        return _result(primary, tmp_path / 'repo-integration-dev')

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(module, 'export_submit_branch', _fake_export_submit_branch)
    silence_emit_lines(monkeypatch, module)

    code = module._run(  # noqa: SLF001
        TestNamespace(
            source_branch='demo',
            path='repo-integration-dev',
            expected_primary_branch=' dev ',
            submit_branch=' submit/demo ',
            remote_branch=' submit/demo-review ',
            push=False,
        ),
        current_root=primary,
    )

    assert code == 0
    assert calls['args'] == (primary,)
    assert calls['kwargs']['target_path'] == (tmp_path / 'repo-integration-dev').resolve()
    assert calls['kwargs']['expected_primary_branch'] == 'dev'
    assert calls['kwargs']['submit_branch'] == 'submit/demo'
    assert calls['kwargs']['remote_submit_branch'] == 'submit/demo-review'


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
            path=kwargs['path'],
            expected_primary_branch=kwargs['expected_primary_branch'],
            submit_branch=kwargs['submit_branch'],
            remote_branch=kwargs['remote_branch'],
            push=kwargs['push'],
        )

    monkeypatch.setattr(module, 'prepare_cli_args', _fake_prepare_cli_args, raising=False)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    def _fake_run(args: object, *, current_root: object) -> int:
        calls['run'] = (args, current_root)
        return 17

    monkeypatch.setattr(module, '_run', _fake_run)

    code = module.run(
        ctx=ctx,
        source_branch='demo',
        path='target',
        expected_primary_branch='dev',
        submit_branch='submit/demo',
        remote_branch='submit/demo-review',
        push=True,
        config_path='config.toml',
        config_section='tools.submit',
        log_json=True,
    )

    assert code == 17
    assert calls['ctx'] is ctx
    assert calls['run'][0].source_branch == 'demo'
    assert calls['run'][0].path == 'target'
    assert calls['run'][0].expected_primary_branch == 'dev'
    assert calls['run'][0].submit_branch == 'submit/demo'
    assert calls['run'][0].remote_branch == 'submit/demo-review'
    assert calls['run'][0].push is True
    assert calls['cli_kwargs']['config_path'] == 'config.toml'
    assert calls['cli_kwargs']['config_section'] == 'tools.submit'
    assert calls['cli_kwargs']['log_json'] is True
    assert calls['cli_kwargs']['script_path'] == Path(module.__file__).resolve()
    assert calls['run'][1] == tmp_path
