"""Tests for CLI help contract helpers."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from typing import Any

import pytest

import di_effect_tooling.repo.runtime.checks.cli.help_contract as module
from di_effect_tooling.cli.metadata.inventory.entry import CliEntry

# ============================================================================
# Tests
# ============================================================================


def test_extract_help_semantics_collects_options_and_version_flag() -> None:
    output = """
    Options
      --config PATH     Config file.
      --cache/--no-cache
      -v                Verbose output.
      --version         Show version and exit.
      --help            Show this message and exit.
    """

    semantics = module.extract_help_semantics(output)

    assert semantics == {
        'options': ['--cache', '--config', '--help', '--no-cache', '--version'],
        'short_options': ['-v'],
        'version_flag': True,
    }


def test_extract_help_semantics_rejects_version_value_option() -> None:
    output = """
    Options
      --version TEXT    Resource version.
      --help           Show this message and exit.
    """

    assert module.extract_help_semantics(output)['version_flag'] is False


def test_compare_help_contracts_reports_missing_new_and_changed_rows() -> None:
    expected = {
        'commands': [
            {
                'command': 'di-effect alpha',
                'source': 'alpha.py',
                'help_exit_code': 0,
                'options': ['--help'],
                'short_options': [],
                'version_flag': False,
            },
            {
                'command': 'di-effect removed',
                'source': 'removed.py',
                'help_exit_code': 0,
                'options': [],
                'short_options': [],
                'version_flag': False,
            },
        ]
    }
    actual = {
        'commands': [
            {
                'command': 'di-effect alpha',
                'source': 'alpha.py',
                'help_exit_code': 2,
                'options': ['--help'],
                'short_options': ['-h'],
                'version_flag': False,
            },
            {
                'command': 'di-effect added',
                'source': 'added.py',
                'help_exit_code': 0,
                'options': [],
                'short_options': [],
                'version_flag': False,
            },
        ]
    }

    issues = module.compare_help_contracts(expected, actual)

    assert issues == [
        'di-effect removed: command missing from current CLI inventory',
        'di-effect added: command missing from tracked help contract lock',
        'di-effect alpha: help_exit_code changed',
        'di-effect alpha: short_options changed',
    ]


def test_command_to_help_argv_uses_repo_local_entrypoint_for_di_effect() -> None:
    argv = module._command_to_help_argv('di-effect repo check cli smoke', Path('/repo'))  # noqa: SLF001

    assert argv == ['/repo/di-effect', 'repo', 'check', 'cli', 'smoke', '--help']


def test_command_to_help_argv_uses_active_python_for_python_commands() -> None:
    argv = module._command_to_help_argv('python -m example.tool', Path('/repo'))  # noqa: SLF001

    assert argv == [sys.executable, '-m', 'example.tool', '--help']


def test_build_help_contract_preserves_inventory_order_and_worker_count(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    entries = [
        CliEntry(command='di-effect alpha', purpose='Alpha.', source='alpha.py'),
        CliEntry(command='di-effect beta', purpose='Beta.', source='beta.py'),
    ]
    observed: dict[str, Any] = {}

    def _map_ordered_tasks(
        tasks: list[CliEntry],
        *,
        runner: object,
        workers: int,
    ) -> list[dict[str, object]]:
        observed['workers'] = workers
        return [
            {
                'command': entry.command,
                'source': entry.source,
                'help_exit_code': 0,
                'options': ['--help'],
                'short_options': [],
                'version_flag': False,
            }
            for entry in tasks
        ]

    monkeypatch.setattr(module, 'build_cli_inventory', lambda _root: entries)
    monkeypatch.setattr(module, 'map_ordered_tasks', _map_ordered_tasks)

    contract = module.build_help_contract(tmp_path, jobs=1, timeout=0.1)

    assert observed == {'workers': 1}
    assert contract['version'] == module.LOCK_VERSION
    assert [row['command'] for row in contract['commands']] == [
        'di-effect alpha',
        'di-effect beta',
    ]
