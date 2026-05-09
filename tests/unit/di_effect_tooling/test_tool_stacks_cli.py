"""Tests for di_effect_tooling.tools.stacks.command."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from typer.testing import CliRunner

import di_effect_tooling.cli.metadata.inventory.build as build_inventory
import di_effect_tooling.tools.stacks.command as module
from di_effect_tooling.cli.runtime_support.entrypoint import CLIError
from di_effect_tooling.repo.runtime.paths.root import repo_root
from tests._namespace import command_result

# ============================================================================
# Test Data
# ============================================================================

runner = CliRunner()

# ============================================================================
# Tests
# ============================================================================


def test_resolve_compose_command_for_integration_up() -> None:
    command = module.resolve_stack_command('integration', 'up', variant=None, extra_args=())

    assert command.launcher == 'compose'
    assert command.variant == 'integration'
    assert command.argv[:2] == ('docker', 'compose')
    assert 'tools/integration/docker-compose.integration.yml' in command.argv
    assert '--project-name' in command.argv
    assert command.argv[command.argv.index('--project-name') + 1] == 'di-effect-integration'
    assert command.argv[-1] == 'up'


def test_resolve_compose_command_requires_variant_for_bi() -> None:
    with pytest.raises(CLIError, match='multiple compose variants'):
        module.resolve_stack_command('bi', 'up', variant=None, extra_args=())


def test_resolve_compose_command_with_variant_for_bi() -> None:
    command = module.resolve_stack_command('bi', 'up', variant='metabase', extra_args=())

    assert command.launcher == 'compose'
    assert command.variant == 'metabase'
    assert 'tools/bi/docker-compose.metabase.yml' in command.argv
    assert command.argv[command.argv.index('--project-name') + 1] == 'di-effect-metabase'


def test_resolve_autonomy_temporal_status_maps_to_temporal_runtime() -> None:
    command = module.resolve_stack_command(
        'autonomy',
        'status',
        variant='temporal',
        extra_args=(),
    )

    assert command.launcher == 'command'
    assert command.variant == 'temporal'
    assert command.argv[:4] == ('./di-effect', 'repo', 'temporal', 'runtime')
    assert command.argv[4:] == ('status',)


def test_resolve_mcp_command_passthrough() -> None:
    command = module.resolve_stack_command(
        'mcp',
        'doctor',
        variant=None,
        extra_args=('--json',),
    )

    assert command.launcher == 'command'
    assert command.argv == ('./di-effect', 'workspace', 'mcp', 'doctor', '--json')


def test_resolve_dolphindb_bootstrap_command() -> None:
    command = module.resolve_stack_command(
        'dolphindb',
        'bootstrap-admin',
        variant=None,
        extra_args=('--help',),
    )

    assert command.launcher == 'command'
    assert command.action == 'bootstrap-admin'
    assert command.argv[:4] == ('./di-effect', 'tools', 'dolphindb', 'bootstrap-admin')
    assert command.argv[4:] == ('--help',)


def test_resolve_autonomy_temporal_rejects_undeclared_action() -> None:
    with pytest.raises(CLIError, match='supports: doctor, recover, restart, start, status, stop'):
        module.resolve_stack_command(
            'autonomy',
            'reap-orphans',
            variant='temporal',
            extra_args=(),
        )


def test_list_stacks_reports_empty_match_set(monkeypatch: pytest.MonkeyPatch) -> None:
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


def test_show_bi_reports_variants(monkeypatch: pytest.MonkeyPatch) -> None:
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


def test_show_mcp_reports_launcher_profile(monkeypatch: pytest.MonkeyPatch) -> None:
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
    assert 'di-effect workspace mcp' in report
    assert 'examples=sync-local-clients,sync-pkgdata,sync-examples,server' in report


def test_up_cli_injects_detached_for_compose(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def _capture(argv: object, cwd: object = None, **_kwargs: object) -> object:
        captured['argv'] = tuple(argv)
        captured['cwd'] = cwd
        return command_result()

    monkeypatch.setattr(module, 'run_command', _capture)

    result = runner.invoke(module.app, ['up', 'agentic'])

    assert result.exit_code == 0
    assert captured['cwd'] == repo_root()
    assert captured['argv'][-1] == '-d'
    assert 'tools/agentic/docker-compose.agentic-tools.yml' in captured['argv']


def test_cli_inventory_includes_tool_stacks_module() -> None:
    root = repo_root()
    entries = build_inventory.build_cli_inventory(root)
    commands = {entry.command for entry in entries}

    assert 'di-effect tools stacks' in commands
