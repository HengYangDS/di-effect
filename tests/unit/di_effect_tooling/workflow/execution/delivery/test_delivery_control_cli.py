"""CLI tests for the package-owned delivery control surface."""

# ============================================================================
# Imports
# ============================================================================

import pytest
from typer.testing import CliRunner

import di_effect_tooling.workflow.execution.delivery.control as module
from tests._factories import capture_run_local_prepared_command

# ============================================================================
# Test Data
# ============================================================================

RUNNER = CliRunner()

# ============================================================================
# Private Helpers
# ============================================================================


def _capture_run_local_prepared_command(monkeypatch: pytest.MonkeyPatch) -> object:
    calls = {}
    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(calls, return_code=0),
    )
    return calls


# ============================================================================
# Tests
# ============================================================================


def test_app_help_lists_delivery_subcommands() -> None:
    result = RUNNER.invoke(module.app, ['--help'])

    assert result.exit_code == 0
    assert 'examples' in result.stdout
    assert 'golden-path' in result.stdout


def test_examples_subcommand_dispatches_to_canonical_runner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _capture_run_local_prepared_command(monkeypatch)

    result = RUNNER.invoke(
        module.app,
        [
            'examples',
            '--include-e2e',
            '--verbose-output',
            '--env-file',
            '.config/env/integration/.env.local',
            '--evidence-dir',
            'var/evidence/examples',
            '--evidence-tag',
            'smoke',
        ],
    )

    assert result.exit_code == 0
    assert calls['kwargs']['runner'] is module.run_examples
    assert calls['command_locals']['include_e2e'] is True
    assert calls['command_locals']['verbose_output'] is True
    assert calls['command_locals']['env_file'] == '.config/env/integration/.env.local'
    assert calls['command_locals']['evidence_dir'] == 'var/evidence/examples'
    assert calls['command_locals']['evidence_tag'] == 'smoke'


def test_golden_path_subcommand_dispatches_to_canonical_runner(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = _capture_run_local_prepared_command(monkeypatch)

    result = RUNNER.invoke(
        module.app,
        [
            'golden-path',
            '--artifacts-dir',
            'var/artifacts/golden-path',
            '--run-id',
            'demo-run',
            '--clean',
            '--verbose-output',
            '--evidence-dir',
            'var/evidence/golden-path',
            '--evidence-tag',
            'delivery',
        ],
    )

    assert result.exit_code == 0
    assert calls['kwargs']['runner'] is module.run_golden_path
    assert calls['command_locals']['artifacts_dir'] == 'var/artifacts/golden-path'
    assert calls['command_locals']['run_id'] == 'demo-run'
    assert calls['command_locals']['clean'] is True
    assert calls['command_locals']['verbose_output'] is True
    assert calls['command_locals']['evidence_dir'] == 'var/evidence/golden-path'
    assert calls['command_locals']['evidence_tag'] == 'delivery'
