"""Tests for workflow Graphviz resolution helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.automation.optimize.agentic.workflow.graphviz as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_graphviz_bin_dir_honors_env_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    suffix = '.exe' if module.os.name == 'nt' else ''
    graphviz_dir = tmp_path / 'graphviz' / 'bin'
    graphviz_dir.mkdir(parents=True, exist_ok=True)
    (graphviz_dir / f'dot{suffix}').write_text('dot\n', encoding='utf-8')
    (graphviz_dir / f'unflatten{suffix}').write_text('unflatten\n', encoding='utf-8')
    monkeypatch.setenv('DI_EFFECT_GRAPHVIZ_BIN', str(graphviz_dir))
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)

    resolved = module.resolve_graphviz_bin_dir()

    assert resolved == graphviz_dir.resolve()


def test_resolve_graphviz_bin_dir_accepts_env_override_command_name(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    suffix = '.exe' if module.os.name == 'nt' else ''
    graphviz_dir = tmp_path / 'graphviz' / 'bin'
    graphviz_dir.mkdir(parents=True, exist_ok=True)
    (graphviz_dir / f'dot{suffix}').write_text('dot\n', encoding='utf-8')
    (graphviz_dir / f'unflatten{suffix}').write_text('unflatten\n', encoding='utf-8')
    resolved_dot = graphviz_dir / f'dot{suffix}'
    monkeypatch.setenv('DI_EFFECT_GRAPHVIZ_BIN', 'custom-dot')
    monkeypatch.setattr(
        module,
        'find_executable',
        lambda name: str(resolved_dot) if name == 'custom-dot' else None,
    )

    resolved = module.resolve_graphviz_bin_dir()

    assert resolved == graphviz_dir.resolve()


def test_resolve_graphviz_bin_dir_uses_programfiles_env_anchor(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    program_files = tmp_path / 'Program Files'
    graphviz_dir = program_files / 'Graphviz' / 'bin'
    graphviz_dir.mkdir(parents=True, exist_ok=True)
    (graphviz_dir / 'dot.exe').write_text('dot\n', encoding='utf-8')
    (graphviz_dir / 'unflatten.exe').write_text('unflatten\n', encoding='utf-8')
    monkeypatch.delenv('DI_EFFECT_GRAPHVIZ_BIN', raising=False)
    monkeypatch.setattr(module.os, 'name', 'nt', raising=False)
    monkeypatch.setenv('PROGRAMFILES', str(program_files))
    monkeypatch.delenv('ProgramW6432', raising=False)
    monkeypatch.delenv('ProgramFiles(x86)', raising=False)
    monkeypatch.setattr(module, 'find_executable', lambda _name: None)

    resolved = module.resolve_graphviz_bin_dir()

    assert resolved == graphviz_dir.resolve()


def test_build_env_with_graphviz_bin_prepends_path_once(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    graphviz_bin = tmp_path / 'graphviz' / 'bin'
    monkeypatch.setenv('PATH', '/usr/bin')

    env = module.build_env_with_graphviz_bin(graphviz_bin)

    assert env['PATH'] == str(graphviz_bin) + module.os.pathsep + '/usr/bin'


def test_build_env_with_graphviz_bin_avoids_duplicate_prefix(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    graphviz_bin = tmp_path / 'graphviz' / 'bin'
    current_path = str(graphviz_bin) + module.os.pathsep + '/usr/bin'
    monkeypatch.setenv('PATH', current_path)

    env = module.build_env_with_graphviz_bin(graphviz_bin)

    assert env['PATH'] == current_path
