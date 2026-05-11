"""Tests for resource-tool entrypoints."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from typer.testing import CliRunner

import di_effect_tooling.repo.resource.catalog.generation.defaults as defaults
import di_effect_tooling.repo.resource.cli.tool.control as resource_tool

# ============================================================================
# Test Data
# ============================================================================

RUNNER = CliRunner()
APP = resource_tool.build_resource_tool_app()

# ============================================================================
# Tests
# ============================================================================


def test_lock_command_uses_public_registry_entrypoint(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _fake_run_registry(args: object) -> int:  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(resource_tool.commands, 'run_registry', _fake_run_registry)

    result = RUNNER.invoke(APP, ['lock'])

    assert result.exit_code == 0
    args = captured['args']
    assert args.check is False
    assert args.packs_root == str(defaults.DEFAULT_PACKS_ROOT)
    assert args.registry == str(defaults.DEFAULT_REGISTRY_PATH)
    assert args.lock == str(defaults.DEFAULT_LOCK_PATH)
    assert args.release == defaults.DEFAULT_RELEASE


def test_check_command_uses_public_registry_entrypoint(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _fake_run_registry(args: object) -> int:  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(resource_tool.commands, 'run_registry', _fake_run_registry)

    result = RUNNER.invoke(APP, ['check'])

    assert result.exit_code == 0
    assert captured['args'].check is True


def test_add_command_uses_resource_runtime_entrypoint(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _fake_run_add(args: object) -> int:  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(resource_tool.commands, 'run_resource_add', _fake_run_add)

    result = RUNNER.invoke(APP, ['add', '--name', 'demo'])

    assert result.exit_code == 0
    args = captured['args']
    assert args.name == 'demo'
    assert args.resource_type == 'sql'
    assert args.pack == 'examples'
    assert args.registry == str(defaults.DEFAULT_REGISTRY_PATH)


def test_health_command_uses_public_health_entrypoint(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _fake_run_health(args: object) -> int:  # noqa: ANN001
        captured['args'] = args
        return 0

    monkeypatch.setattr(resource_tool.commands, 'run_resource_health', _fake_run_health)

    result = RUNNER.invoke(APP, ['health'])

    assert result.exit_code == 0
    assert captured['args'].packs_root == str(defaults.DEFAULT_PACKS_ROOT)
