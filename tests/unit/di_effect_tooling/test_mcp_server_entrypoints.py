"""Tests for MCP server entrypoint rerouting."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner

# ============================================================================
# Test Data
# ============================================================================

RUNNER = CliRunner()
SERVER_MODULES = (
    'di_effect_tooling.mcp.servers.control_plane',
    'di_effect_tooling.mcp.servers.runbook',
    'di_effect_tooling.mcp.servers.spec_native',
    'di_effect_tooling.mcp.servers.ssot',
)

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.parametrize('module_name', SERVER_MODULES)
def test_server_callback_reroutes_before_runtime(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, module_name: object
) -> None:
    module = importlib.import_module(module_name)
    calls = []

    def _fake_run_cli_mcp_server_callback(**kwargs: object) -> object:  # noqa: ANN001
        calls.append(dict(kwargs))
        return object()

    monkeypatch.setattr(
        module,
        'run_cli_mcp_server_callback',
        _fake_run_cli_mcp_server_callback,
    )

    result = RUNNER.invoke(module.app, ['--root', str(tmp_path)])

    assert result.exit_code == 0
    assert calls[0]['root'] == str(tmp_path)
    assert calls[0]['module_name'] == module.MODULE_NAME
    assert calls[0]['module_file'] == module.Path(module.__file__)
    assert calls[0]['active_root_env'] == module._ACTIVE_ROOT_ENV  # noqa: SLF001


@pytest.mark.parametrize('module_name', SERVER_MODULES)
def test_server_main_reroutes_before_run_app(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, module_name: object
) -> None:
    module = importlib.import_module(module_name)
    calls = []
    monkeypatch.setattr(sys, 'argv', ['python', '--root', str(tmp_path)])

    def _fake_run_cli_mcp_server_entrypoint(app: object, **kwargs: object) -> int:  # noqa: ANN001
        calls.append((app, dict(kwargs)))
        return 23

    monkeypatch.setattr(
        module,
        'run_cli_mcp_server_entrypoint',
        _fake_run_cli_mcp_server_entrypoint,
    )

    exit_code = module.main()

    assert exit_code == 23
    assert calls[0][0] is module.app
    assert calls[0][1]['module_name'] == module.MODULE_NAME
    assert calls[0][1]['module_file'] == module.Path(module.__file__)
    assert calls[0][1]['active_root_env'] == module._ACTIVE_ROOT_ENV  # noqa: SLF001


@pytest.mark.parametrize('module_name', SERVER_MODULES)
def test_server_main_returns_reroute_exit_without_running_app(
    monkeypatch: pytest.MonkeyPatch, module_name: object
) -> None:
    module = importlib.import_module(module_name)
    monkeypatch.setattr(sys, 'argv', ['python'])
    monkeypatch.setattr(
        module,
        'run_cli_mcp_server_entrypoint',
        lambda _app, **_kwargs: 19,
    )

    assert module.main() == 19
