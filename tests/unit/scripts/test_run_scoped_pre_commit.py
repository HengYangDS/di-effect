"""Tests for scripts.run.run_scoped_pre_commit."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from scripts.run import run_scoped_pre_commit

# ============================================================================
# Tests
# ============================================================================


def test_resolve_scope_files_prefers_explicit_files(monkeypatch, tmp_path: Path):
    root = tmp_path
    monkeypatch.setattr(
        run_scoped_pre_commit,
        'git_changed_files',
        lambda *_args, **_kwargs: ['ignored.py'],
    )

    result = run_scoped_pre_commit._resolve_scope_files(  # noqa: SLF001
        root,
        ['pkg\\demo.py', 'pkg/demo.py', ''],
    )

    assert result == ['pkg/demo.py']


def test_require_pre_commit_runtime_raises_when_dependency_missing(monkeypatch):
    monkeypatch.setattr(run_scoped_pre_commit, 'pre_commit_run', None)
    monkeypatch.setattr(run_scoped_pre_commit, 'Store', None)

    with pytest.raises(ImportError, match='pre-commit is required'):
        run_scoped_pre_commit._require_pre_commit_runtime()  # noqa: SLF001


def test_build_scope_snapshot_changes_when_file_changes(tmp_path: Path):
    path = tmp_path / 'demo.py'
    path.write_text('print("before")\n', encoding='utf-8')

    before = run_scoped_pre_commit._build_scope_snapshot(  # noqa: SLF001
        tmp_path,
        ['demo.py'],
    )
    path.write_text('print("after")\n', encoding='utf-8')
    after = run_scoped_pre_commit._build_scope_snapshot(  # noqa: SLF001
        tmp_path,
        ['demo.py'],
    )

    assert before != after


def test_cli_collects_legacy_trailing_files(monkeypatch):
    captured = {}

    def _fake_run(args):  # noqa: ANN001
        captured['config'] = args.config
        captured['files'] = list(args.files)
        return 0

    monkeypatch.setattr(run_scoped_pre_commit, '_run', _fake_run)

    result = CliRunner().invoke(
        run_scoped_pre_commit.app,
        [
            '--pre-commit-config',
            'custom.yaml',
            '--files',
            'pkg/demo.py',
            'pkg/extra.py',
        ],
    )

    assert result.exit_code == 0
    assert captured['config'] == 'custom.yaml'
    assert captured['files'] == ['pkg/demo.py', 'pkg/extra.py']


def test_run_scoped_pre_commit_patches_pre_commit_diff(monkeypatch, tmp_path: Path):
    path = tmp_path / 'demo.py'
    path.write_text('print("before")\n', encoding='utf-8')
    original_get_diff = run_scoped_pre_commit.pre_commit_run._get_diff
    captured = {}

    def fake_run(config_file, store, args, environ):  # noqa: ANN001
        captured['config_file'] = config_file
        captured['store'] = store
        captured['files'] = list(args.files)
        before = run_scoped_pre_commit.pre_commit_run._get_diff()
        path.write_text('print("after")\n', encoding='utf-8')
        after = run_scoped_pre_commit.pre_commit_run._get_diff()
        captured['snapshot_changed'] = before != after
        captured['manifest_env'] = environ.get('DI_EFFECT_CHANGED_FILES_MANIFEST')
        return 0

    monkeypatch.setattr(run_scoped_pre_commit.pre_commit_run, 'run', fake_run)
    monkeypatch.setattr(run_scoped_pre_commit, 'Store', lambda: 'store')
    monkeypatch.setenv('DI_EFFECT_CHANGED_FILES_MANIFEST', 'var/tools/autonomous/cache/scope.txt')

    result = run_scoped_pre_commit._run_scoped_pre_commit(  # noqa: SLF001
        root=tmp_path,
        config_file=str(tmp_path / '.pre-commit-fast.yaml'),
        run_args=SimpleNamespace(files=['demo.py']),
        scope_files=['demo.py'],
    )

    assert result == 0
    assert captured['files'] == ['demo.py']
    assert captured['snapshot_changed'] is True
    assert captured['store'] == 'store'
    assert run_scoped_pre_commit.pre_commit_run._get_diff is original_get_diff
