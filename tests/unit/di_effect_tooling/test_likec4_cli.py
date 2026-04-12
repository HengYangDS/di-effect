"""Tests for di_effect_tooling.tools.likec4."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.tools.likec4 as module

# ============================================================================
# Helpers
# ============================================================================


def _passthrough_prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(**kwargs)


def _likec4_paths(root: Path) -> SimpleNamespace:
    return SimpleNamespace(
        root=root,
        tools_root=root / 'tools',
        state_root=root / 'state',
        cache_root=root / 'cache',
        output_root=root / 'artifacts',
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_reports_missing_working_directory(monkeypatch, tmp_path):
    emitted = []
    monkeypatch.setattr(module, 'prepare_cli_args', _passthrough_prepare_cli_args)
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


def test_run_reports_missing_binary_after_install(monkeypatch, tmp_path):
    emitted = []
    tmp_path.mkdir(parents=True, exist_ok=True)
    monkeypatch.setattr(module, 'prepare_cli_args', _passthrough_prepare_cli_args)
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


def test_ensure_installed_reports_when_no_install(monkeypatch, tmp_path):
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
