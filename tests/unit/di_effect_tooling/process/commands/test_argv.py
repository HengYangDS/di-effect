"""Tests for process command builders."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.process.commands.argv as build_commands
import di_effect_tooling.process.commands.rendering as render_commands
import di_effect_tooling.process.commands.rows as command_rows

# ============================================================================
# Tests
# ============================================================================


def test_build_command_row_normalizes_sequence_metadata() -> None:
    row = command_rows.build_command_row(
        ['python', '-m', 'demo'],
        stage='baseline',
        label='demo lane',
        expected_exit_codes=(0, 1),
        retry_on_substrings=('timeout', 'reset'),
        ignored=None,
    )

    assert row == {
        'command': ['python', '-m', 'demo'],
        'stage': 'baseline',
        'label': 'demo lane',
        'expected_exit_codes': [0, 1],
        'retry_on_substrings': ['timeout', 'reset'],
    }


def test_build_control_plane_cli_command_uses_public_di_effect_surface() -> None:
    assert build_commands.build_control_plane_cli_command('doctor', '--json-lines') == [
        'di-effect',
        'control-plane',
        'doctor',
        '--json-lines',
    ]
    assert build_commands.build_control_plane_cli_command(
        'init', python_executable='python-alt'
    ) == [
        'di-effect',
        'control-plane',
        'init',
    ]


def test_build_di_effect_command_text_uses_public_entrypoint() -> None:
    assert (
        build_commands.build_di_effect_command_text(
            'repo',
            'check',
            'mcp',
            'render',
        )
        == 'di-effect repo check mcp render'
    )


def test_build_repo_local_di_effect_command_uses_public_entrypoint(tmp_path: Path) -> None:
    assert build_commands.build_repo_local_di_effect_command(
        tmp_path,
        'control-plane',
        'status',
    ) == [str(tmp_path / 'di-effect'), 'control-plane', 'status']


def test_build_control_plane_cli_command_text_uses_public_entrypoint() -> None:
    assert (
        build_commands.build_control_plane_cli_command_text(
            'pulse',
            '--summary',
            'fresh summary',
        )
        == 'di-effect control-plane pulse --summary "fresh summary"'
    )


def test_build_module_command_supports_python_override_for_external_tools() -> None:
    assert build_commands.build_module_command(
        'pytest',
        '-q',
        python_executable='python-alt',
    ) == ['python-alt', '-m', 'pytest', '-q']


def test_build_module_command_maps_doctor_root_to_di_effect() -> None:
    assert build_commands.build_module_command(
        'di_effect_cli.doctor',
        'control-plane',
        'status',
        python_executable='python-alt',
    ) == ['di-effect', 'doctor', 'control-plane', 'status']


def test_build_module_command_rejects_unregistered_repo_modules() -> None:
    with pytest.raises(ValueError, match='not registered in the command-plane catalog'):
        build_commands.build_module_command('di_effect_tooling.private.unregistered')


def test_format_command_quotes_whitespace_and_skips_blanks() -> None:
    rendered = render_commands.format_command(['python', '-m', 'demo', 'two words', '', '  '])

    assert rendered == 'python -m demo "two words"'
