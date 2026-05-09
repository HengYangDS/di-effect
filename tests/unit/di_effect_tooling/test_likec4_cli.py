"""Tests for di_effect_tooling.tools.likec4.command."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path

import pytest

import di_effect_tooling.tools.likec4.command as module
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _passthrough_prepare_cli_args(_ctx: object, **kwargs: object) -> object:
    return TestNamespace(**kwargs)


def _likec4_paths(root: Path) -> TestNamespace:
    return TestNamespace(
        root=root,
        tools_root=root / 'tools',
        state_root=root / 'state',
        cache_root=root / 'cache',
        output_root=root / 'artifacts',
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_reports_missing_working_directory(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    emitted = []
    monkeypatch.setattr(module, 'prepare_cli_args', _passthrough_prepare_cli_args, raising=False)
    monkeypatch.setattr(module, '_resolve_likec4_paths', lambda: _likec4_paths(tmp_path))
    monkeypatch.setattr(module, 'emit_report', lambda message, **_kwargs: emitted.append(message))

    assert (
        module.run(
            None,
            cwd=tmp_path / 'missing',
            install=False,
            force_install=False,
            command=['--help'],
        )
        == 1
    )

    report = emitted[-1]
    assert report.startswith('LikeC4 Run Failed\n')
    assert 'Working directory' in report
    assert 'missing' in report


def test_run_reports_missing_binary_after_install(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    emitted = []
    tmp_path.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'prepare_cli_args', _passthrough_prepare_cli_args, raising=False)
    monkeypatch.setattr(module, '_resolve_likec4_paths', lambda: _likec4_paths(tmp_path))
    monkeypatch.setattr(module, '_ensure_installed', lambda **_kwargs: None)
    monkeypatch.setattr(module, 'emit_report', lambda message, **_kwargs: emitted.append(message))

    assert (
        module.run(
            None,
            cwd=tmp_path,
            install=True,
            force_install=False,
            command=['--help'],
        )
        == 1
    )

    report = emitted[-1]
    assert report.startswith('LikeC4 Setup Failed\n')
    assert 'Expected binary' in report
    assert 'likec4' in report


def test_ensure_installed_reports_when_no_install(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    emitted = []
    monkeypatch.setattr(module, 'emit_report', lambda message, **_kwargs: emitted.append(message))

    assert (
        module._ensure_installed(
            state_root=tmp_path / 'state',
            tools_root=tmp_path / 'tools',
            cache_root=tmp_path / 'cache',
            install=False,
            force=False,
        )
        == 1
    )

    report = emitted[-1]
    assert report.startswith('LikeC4 Setup Failed\n')
    assert 'LikeC4 is not installed' in report
    assert '--no-install' in report


def test_ensure_installed_passes_repo_npm_env_overrides(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    state_root = tmp_path / 'state'
    tools_root = tmp_path / 'tools'
    cache_root = tmp_path / 'cache'
    tools_root.mkdir(parents=True, exist_ok=True)
    (tools_root / 'package.json').write_text('{}\n', encoding='utf-8')
    (tools_root / 'package-lock.json').write_text('{}\n', encoding='utf-8')
    monkeypatch.setenv('HOME', '/tmp/home')
    monkeypatch.setattr(module, 'require_executable', lambda *_args, **_kwargs: 'npm')
    captured = {}

    def _fake_run_command(command: object, *, cwd: object, env: object) -> object:  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env)
        return subprocess.CompletedProcess(command, 0, '', '')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)

    assert (
        module._ensure_installed(
            state_root=state_root,
            tools_root=tools_root,
            cache_root=cache_root,
            install=True,
            force=True,
        )
        == 0
    )
    assert captured['command'] == ['npm', 'ci', '--no-audit', '--no-fund']
    assert captured['cwd'] == state_root
    assert captured['env']['HOME'] == '/tmp/home'
    assert captured['env']['NPM_CONFIG_CACHE'] == str(cache_root)
    assert captured['env']['NPM_CONFIG_AUDIT'] == 'false'
    assert captured['env']['NPM_CONFIG_FUND'] == 'false'
    assert captured['env']['NPM_CONFIG_UPDATE_NOTIFIER'] == 'false'
