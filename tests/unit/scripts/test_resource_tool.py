"""Tests for scripts.generate.resource_tool CLI delegation."""

# ============================================================================
# Imports
# ============================================================================

import sys
from types import SimpleNamespace

from typer.testing import CliRunner

from scripts.generate import resource_tool

# ============================================================================
# Config
# ============================================================================

RUNNER = CliRunner()

# ============================================================================
# Tests
# ============================================================================


def test_lock_command_uses_public_registry_entrypoint(monkeypatch):
    captured = {}

    def _fake_run_registry(args):  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(resource_tool, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(resource_tool.registry_tool, 'run_registry', _fake_run_registry)

    result = RUNNER.invoke(resource_tool.app, ['lock'])

    assert result.exit_code == 0
    args = captured['args']
    assert args.check is False
    assert args.packs_root == str(resource_tool.registry_tool.DEFAULT_PACKS_ROOT)
    assert args.registry == str(resource_tool.registry_tool.DEFAULT_REGISTRY_PATH)
    assert args.lock == str(resource_tool.registry_tool.DEFAULT_LOCK_PATH)
    assert args.release == resource_tool.registry_tool.DEFAULT_RELEASE


def test_check_command_uses_public_registry_entrypoint(monkeypatch):
    captured = {}

    def _fake_run_registry(args):  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(resource_tool, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(resource_tool.registry_tool, 'run_registry', _fake_run_registry)

    result = RUNNER.invoke(resource_tool.app, ['check'])

    assert result.exit_code == 0
    assert captured['args'].check is True


def test_run_add_refreshes_registry_via_public_entrypoint(monkeypatch, tmp_path):
    pack_dir = tmp_path / 'packs' / 'examples'
    pack_dir.mkdir(parents=True, exist_ok=True)
    captured = {}

    monkeypatch.setattr(resource_tool, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        resource_tool,
        'resolve_repo_path',
        lambda root, value: (root / value).resolve(),
    )
    monkeypatch.setattr(
        resource_tool, '_load_manifest', lambda _pack_dir: {'scripts_root': 'scripts'}
    )
    monkeypatch.setattr(
        resource_tool,
        '_build_relpath',
        lambda _args, _scripts_root: 'scripts/demo.sql',
    )
    monkeypatch.setattr(resource_tool, '_resolve_stub', lambda _type, _content: '-- stub\n')
    monkeypatch.setattr(resource_tool, 'emit_line', lambda *_args, **_kwargs: None)

    def _fake_run_registry(args):  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(resource_tool.registry_tool, 'run_registry', _fake_run_registry)

    code = resource_tool._run_add(  # noqa: SLF001
        SimpleNamespace(
            name='demo',
            resource_type='sql',
            pack='examples',
            scope='examples',
            domain=[],
            dialect=None,
            version='v1',
            filename=None,
            content=None,
            overwrite=False,
            no_lock=False,
            packs_root='packs',
            registry='resources/registry/resources.json',
            lock='resources/locks/release.lock.json',
            release='local',
        )
    )

    assert code == 0
    assert (pack_dir / 'scripts' / 'demo.sql').read_text(encoding='utf-8') == '-- stub\n'
    args = captured['args']
    assert args.packs_root == 'packs'
    assert args.registry == 'resources/registry/resources.json'
    assert args.lock == 'resources/locks/release.lock.json'
    assert args.release == 'local'
    assert args.check is False


def test_health_command_uses_public_health_entrypoint(monkeypatch):
    captured = {}
    lines = []

    def _fake_run_health_checks(*, python_executable, emit):
        captured['python_executable'] = python_executable
        emit('probe')
        return 0

    monkeypatch.setattr(resource_tool, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(resource_tool, 'emit_line', lines.append)
    monkeypatch.setattr(
        resource_tool.resource_tool_health,
        'run_health_checks',
        _fake_run_health_checks,
    )

    result = RUNNER.invoke(resource_tool.app, ['health'])

    assert result.exit_code == 0
    assert captured['python_executable'] == sys.executable
    assert lines == ['probe']
