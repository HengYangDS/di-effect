"""Tests for the scoped pre-commit package runtime."""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path

import pytest

import di_effect_tooling.repo.pre_commit.scoped as module
from tests._namespace import TestNamespace
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_resolve_scope_files_prefers_explicit_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        'require_frontloaded_changed_scope_paths',
        lambda *_args, **_kwargs: ['ignored.py'],
    )

    result = module._resolve_scope_files(  # noqa: SLF001
        tmp_path,
        ['pkg\\demo.py', 'pkg/demo.py', ''],
    )

    assert result == ['pkg/demo.py']


def test_resolve_scope_files_uses_bound_governance_scope(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(
        module,
        'require_frontloaded_changed_scope_paths',
        lambda *_args, **_kwargs: ('pkg/demo.py', 'pkg/extra.py'),
    )

    result = module._resolve_scope_files(tmp_path, [])  # noqa: SLF001

    assert result == ['pkg/demo.py', 'pkg/extra.py']


def test_build_scope_snapshot_changes_when_file_changes(tmp_path: Path) -> None:
    path = tmp_path / 'demo.py'
    path.write_text('print("before")\n', encoding='utf-8')

    before = module._build_scope_snapshot(  # noqa: SLF001
        tmp_path,
        ['demo.py'],
    )
    path.write_text('print("after")\n', encoding='utf-8')
    after = module._build_scope_snapshot(  # noqa: SLF001
        tmp_path,
        ['demo.py'],
    )

    assert before != after


def test_run_scoped_pre_commit_reports_missing_optional_dependency(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    emitted = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(module, 'pre_commit_run', None)
    monkeypatch.setattr(module, 'Store', None)

    result = module._run_scoped_pre_commit(  # noqa: SLF001
        root=tmp_path,
        config_file=str(tmp_path / '.pre-commit-fast.yaml'),
        run_args=TestNamespace(files=['demo.py']),
        scope_files=['demo.py'],
    )

    assert result == 2
    assert emitted
    assert 'missing optional dependency pre_commit' in emitted[0]


@pytest.mark.skipif(module.pre_commit_run is None, reason='pre-commit is optional on this lane')
def test_run_scoped_pre_commit_patches_pre_commit_diff(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    path = tmp_path / 'demo.py'
    path.write_text('print("before")\n', encoding='utf-8')
    original_get_diff = module.pre_commit_run._get_diff
    captured = {}

    def fake_run(config_file: object, store: object, args: object, environ: object) -> int:  # noqa: ANN001
        captured['config_file'] = config_file
        captured['store'] = store
        captured['files'] = list(args.files)
        before = module.pre_commit_run._get_diff()
        path.write_text('print("after")\n', encoding='utf-8')
        after = module.pre_commit_run._get_diff()
        captured['snapshot_changed'] = before != after
        return 0

    monkeypatch.setattr(module.pre_commit_run, 'run', fake_run)
    monkeypatch.setattr(module, 'Store', lambda: 'store')

    result = module._run_scoped_pre_commit(  # noqa: SLF001
        root=tmp_path,
        config_file=str(tmp_path / '.pre-commit-fast.yaml'),
        run_args=TestNamespace(files=['demo.py']),
        scope_files=['demo.py'],
    )

    assert result == 0
    assert captured['files'] == ['demo.py']
    assert captured['snapshot_changed'] is True
    assert captured['store'] == 'store'
    assert module.pre_commit_run._get_diff is original_get_diff


def test_run_reports_unresolved_scope(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    emitted = capture_emit_lines(monkeypatch, module)
    changed_dirs = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_scope_files', lambda root, explicit: None)
    monkeypatch.setattr(os, 'chdir', changed_dirs.append)

    exit_code = module.run(
        TestNamespace(
            files=[],
            config='.pre-commit-fast.yaml',
            hook_stage='manual',
            hook=None,
            verbose=False,
            color=False,
            fail_fast=False,
            show_diff_on_failure=False,
        )
    )

    assert exit_code == 2
    assert emitted == ['Scoped pre-commit failed: unable to resolve file scope.']
    assert changed_dirs == [tmp_path]


def test_run_executes_canonical_flow(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_resolve_scope_files', lambda root, explicit: ['demo.py'])
    monkeypatch.setattr(os, 'chdir', lambda path: captured.update({'cwd': path}))
    monkeypatch.setattr(
        module,
        '_run_scoped_pre_commit',
        lambda *, root, config_file, run_args, scope_files: (
            captured.update(
                {
                    'root': root,
                    'config_file': config_file,
                    'run_args': run_args,
                    'scope_files': list(scope_files),
                }
            )
            or 7
        ),
    )

    exit_code = module.run(
        TestNamespace(
            files=[],
            config='.pre-commit-fast.yaml',
            hook_stage='manual',
            hook='ruff',
            verbose=True,
            color=True,
            fail_fast=False,
            show_diff_on_failure=True,
        )
    )

    assert exit_code == 7
    assert captured['cwd'] == tmp_path
    assert captured['root'] == tmp_path
    assert captured['config_file'] == str((tmp_path / '.pre-commit-fast.yaml').resolve())
    assert captured['scope_files'] == ['demo.py']
    assert captured['run_args'].files == ['demo.py']
    assert captured['run_args'].hook == 'ruff'
    assert captured['run_args'].hook_stage == 'manual'
    assert captured['run_args'].verbose is True
    assert captured['run_args'].color is True
    assert captured['run_args'].show_diff_on_failure is True
