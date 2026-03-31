"""Tests for di_effect_tooling.tools.stacks."""

# ============================================================================
# Imports
# ============================================================================

import sys
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

import di_effect_tooling.cli.inventory as inventory_module
import di_effect_tooling.tools.stacks as module
from di_effect_tooling.cli.runtime import CLIError
from di_effect_tooling.repo.root import repo_root

# ============================================================================
# Fixtures
# ============================================================================

runner = CliRunner()

# ============================================================================
# Resolution
# ============================================================================


def test_resolve_compose_command_for_integration_up():
    command = module._resolve_stack_command('integration', 'up', variant=None, extra_args=())

    assert command.launcher == 'compose'
    assert command.variant == 'integration'
    assert command.argv[:2] == ('docker', 'compose')
    assert 'tools/integration/docker-compose.integration.yml' in command.argv
    assert '--project-name' in command.argv
    assert command.argv[command.argv.index('--project-name') + 1] == 'di-effect-integration'
    assert command.argv[-1] == 'up'


def test_resolve_compose_command_requires_variant_for_bi():
    with pytest.raises(CLIError, match='multiple compose variants'):
        module._resolve_stack_command('bi', 'up', variant=None, extra_args=())


def test_resolve_compose_command_with_variant_for_bi():
    command = module._resolve_stack_command('bi', 'up', variant='metabase', extra_args=())

    assert command.launcher == 'compose'
    assert command.variant == 'metabase'
    assert 'tools/bi/docker-compose.metabase.yml' in command.argv
    assert command.argv[command.argv.index('--project-name') + 1] == 'di-effect-metabase'


def test_resolve_autonomy_temporal_ps_maps_to_temporal_runtime():
    command = module._resolve_stack_command('autonomy', 'ps', variant='temporal', extra_args=())

    assert command.launcher == 'runtime-manager'
    assert command.variant == 'temporal'
    assert command.argv[:4] == (
        sys.executable,
        '-m',
        'scripts.maintenance.manage_temporal_runtime',
        'status',
    )


def test_resolve_youtrack_ps_maps_to_youtrack_runtime_manager():
    command = module._resolve_stack_command('youtrack', 'ps', variant=None, extra_args=())

    assert command.launcher == 'runtime-manager'
    assert command.variant is None
    assert command.argv[:4] == (
        sys.executable,
        '-m',
        'scripts.maintenance.manage_youtrack_runtime',
        'status',
    )


def test_resolve_mcp_command_passthrough():
    command = module._resolve_stack_command(
        'mcp',
        'doctor',
        variant=None,
        extra_args=('--json',),
    )

    assert command.launcher == 'module'
    assert command.argv == (
        sys.executable,
        '-m',
        'di_effect_tooling.mcp',
        'doctor',
        '--json',
    )


def test_resolve_dolphindb_bootstrap_command():
    command = module._resolve_stack_command(
        'dolphindb',
        'bootstrap-admin',
        variant=None,
        extra_args=('--help',),
    )

    assert command.launcher == 'script'
    assert command.action == 'bootstrap-admin'
    assert command.argv[0] == sys.executable
    assert command.argv[1] == 'tools/dolphindb/scripts/bootstrap_admin.py'
    assert command.argv[2:] == ('--help',)


def test_resolve_dolphindb_alias_canonicalizes_action_without_forwarding():
    command = module._resolve_stack_command(
        'dolphindb',
        'bootstrap',
        variant=None,
        extra_args=(),
    )

    assert command.action == 'bootstrap-admin'
    assert command.argv == (sys.executable, 'tools/dolphindb/scripts/bootstrap_admin.py')


def test_resolve_autonomy_temporal_rejects_undeclared_action():
    with pytest.raises(CLIError, match='supports: doctor, recover, restart, start, status, stop'):
        module._resolve_stack_command('autonomy', 'reap-orphans', variant='temporal', extra_args=())


# ============================================================================
# CLI
# ============================================================================


def test_list_stacks_reports_empty_match_set(monkeypatch):
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda message, **_kwargs: emitted.append(message),
    )

    result = module.list_stacks(area='missing-area')

    assert result == 0
    report = emitted[-1]
    assert report.startswith('Tool Stacks\n')
    assert 'Summary' in report
    assert 'Matched' in report
    assert 'No tool stacks matched the requested filters.' in report


def test_show_bi_reports_variants(monkeypatch):
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda message, **_kwargs: emitted.append(message),
    )
    result = module.show('bi')

    assert result == 0
    report = emitted[-1]
    assert report.startswith('Tool Stack: bi\n')
    assert 'Compose Variants' in report
    assert 'metabase' in report
    assert 'superset' in report


def test_show_mcp_reports_launcher_profile(monkeypatch):
    emitted = []
    monkeypatch.setattr(
        module,
        'emit_report',
        lambda message, **_kwargs: emitted.append(message),
    )
    result = module.show('mcp')

    assert result == 0
    report = emitted[-1]
    assert 'Launcher Profiles' in report
    assert 'di_effect_tooling.mcp' in report
    assert 'examples=doctor,smoke,install,validate-assembly,explain-profile' in report


def test_up_cli_injects_detached_for_compose(monkeypatch):
    captured = {}

    def _capture(argv, cwd=None, **_kwargs):
        captured['argv'] = tuple(argv)
        captured['cwd'] = cwd
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module, 'run_command', _capture)

    result = runner.invoke(module.app, ['up', 'agentic'])

    assert result.exit_code == 0
    assert captured['cwd'] == repo_root()
    assert captured['argv'][-1] == '-d'
    assert 'tools/agentic/docker-compose.agentic-tools.yml' in captured['argv']


# ============================================================================
# Inventory
# ============================================================================


def test_cli_inventory_includes_tool_stacks_module():
    root = repo_root()
    paths = {path.as_posix() for path in inventory_module.iter_cli_module_paths(root)}

    assert any(path.endswith('/di_effect_tooling/tools/stacks.py') for path in paths)
