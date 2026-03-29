"""Tests for scripts.run.run_docker_shadow_exec helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

from scripts.run import run_docker_shadow_exec

# ============================================================================
# Tests
# ============================================================================


def test_normalize_remainder_strips_double_dash():
    result = run_docker_shadow_exec._normalize_remainder(  # noqa: SLF001
        ['--', 'python', '-m', 'scripts.run.run_ci_pipeline']
    )

    assert result == ['python', '-m', 'scripts.run.run_ci_pipeline']


def test_normalize_sync_back_rejects_unknown_mode():
    with pytest.raises(ValueError, match='Invalid --sync-back'):
        run_docker_shadow_exec._normalize_sync_back('invalid')  # noqa: SLF001


def test_snapshot_paths_include_manifest_and_skip_git_locks(monkeypatch, tmp_path: Path):
    manifest_rel = 'var/tools/autonomous/cache/pre-commit-changed-files.txt'
    manifest_path = (
        tmp_path / 'var' / 'tools' / 'autonomous' / 'cache' / 'pre-commit-changed-files.txt'
    )
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text('pkg/demo.py\n', encoding='utf-8')

    git_dir = tmp_path / '.git'
    (git_dir / 'hooks').mkdir(parents=True, exist_ok=True)
    (git_dir / 'HEAD').write_text('ref: refs/heads/dev\n', encoding='utf-8')
    (git_dir / 'index').write_text('index\n', encoding='utf-8')
    (git_dir / 'index.lock').write_text('lock\n', encoding='utf-8')
    (git_dir / 'hooks' / 'pre-commit').write_text('#!/bin/sh\n', encoding='utf-8')

    def _fake_git_null_lines(_root, args):  # noqa: ANN001
        if args[:2] == ['ls-files', '--cached']:
            return ['tracked.py']
        if args[:2] == ['ls-files', '--others']:
            return ['untracked.py']
        raise AssertionError(args)

    monkeypatch.setattr(run_docker_shadow_exec, '_run_git_null_lines', _fake_git_null_lines)

    paths = run_docker_shadow_exec._snapshot_paths(  # noqa: SLF001
        tmp_path,
        {run_docker_shadow_exec.CHANGED_FILES_MANIFEST_ENV: manifest_rel},
    )

    assert 'tracked.py' in paths
    assert 'untracked.py' in paths
    assert '.git/HEAD' in paths
    assert '.git/index' in paths
    assert '.git/index.lock' not in paths
    assert '.git/hooks/pre-commit' not in paths
    assert manifest_rel in paths


def test_cli_routes_to_container_mode_when_docker_marker(monkeypatch):
    captured = {}

    def _fake_run_container(parsed):  # noqa: ANN001
        captured['service'] = parsed.service
        captured['sync_back'] = parsed.sync_back
        captured['command'] = list(parsed.command)
        captured['env_entries'] = list(parsed.env_entries)
        return 0

    monkeypatch.setenv(run_docker_shadow_exec.DOCKER_GATE_MARKER_ENV, '1')
    monkeypatch.setattr(run_docker_shadow_exec, '_run_container', _fake_run_container)

    runner = CliRunner()
    result = runner.invoke(
        run_docker_shadow_exec.app,
        [
            '--service',
            'gate-dev',
            '--sync-back',
            'none',
            '--env',
            'DI_EFFECT_CHANGED_FILES_MANIFEST=var/tools/autonomous/cache/pre-commit.txt',
            '--',
            'python',
            '-m',
            'scripts.run.run_universal_gate',
        ],
    )

    assert result.exit_code == 0
    assert captured['service'] == 'gate-dev'
    assert captured['sync_back'] == 'none'
    assert captured['command'] == ['python', '-m', 'scripts.run.run_universal_gate']
    assert captured['env_entries'] == [
        'DI_EFFECT_CHANGED_FILES_MANIFEST=var/tools/autonomous/cache/pre-commit.txt'
    ]
